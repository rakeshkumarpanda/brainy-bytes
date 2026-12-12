# Detection 1.1: identity threat detection and response. Checked against BeyondTrust's write up of the Okta support
# system breach (detected 2 October 2023: a HAR file with a session cookie was replayed within 30 minutes, an admin
# console policy needing Okta Verify on a managed device blocked it, admin API calls did not have that check, a backdoor
# account "svc_network_backup" was created and disabled, Okta confirmed on 19 October 2023), the OpenID Foundation
# release of 16 September 2025 finalising Shared Signals Framework 1.0, CAEP 1.0 and RISC 1.0, Gartner's naming of
# ITDR in 2022, and Microsoft Entra ID Protection and Okta ThreatInsight documentation. Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, controls, detect

chapter('zt-itdr')
K = Kit()

K.code('travel', r'''
# Impossible travel: two sign ins too far apart for the time between them
from math import radians, sin, cos, asin, sqrt

def km(a, b):
    la1, lo1, la2, lo2 = map(radians, (*a, *b))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))

signins = [("09:00", "Mumbai", (19.08, 72.88), 0), ("09:40", "Kuala Lumpur", (3.14, 101.69), 40)]
(t1, c1, p1, m1), (t2, c2, p2, m2) = signins
dist = km(p1, p2)
speed = dist / ((m2 - m1) / 60)
print(f"{c1} {t1} to {c2} {t2}: {dist:.0f} km in {m2 - m1} min")
print(f"speed needed: {speed:.0f} km/h")
print("ALERT: impossible travel" if speed > 900 else "ok")
''')

K.lesson('why', 'Why identity needs its own detection', f'''
{talk('Most attacks today do not break in, they log in. A stolen password, a replayed session cookie or a forged token looks like a normal user to a firewall. Identity threat detection and response, ITDR, watches the identity systems themselves: sign ins, tokens, admin changes, new apps and new trust settings. A real case: on 2 October 2023 an admin at BeyondTrust uploaded a browser log file to Okta support. The file held a live session cookie. Okta’s support system had been breached, and within 30 minutes an attacker replayed the cookie. BeyondTrust’s own identity detections caught it the same day.')}
{case('Okta support system and BeyondTrust', '2 October 2023, Okta confirmed on 19 October 2023', 'A session cookie inside a support upload was replayed from a VPN address. A device policy blocked the admin console, but admin API calls worked, and the attacker created a backdoor account named svc_network_backup.', 'Strip secrets from support files, apply the same checks to API calls as to consoles, and alert on new admin-like accounts. BeyondTrust disabled the account before it was used.')}
{risk('Admin consoles, identity provider settings, federation trusts and every app that trusts the identity provider.')}
{scene('the school gate guard', '<p>A guard who only checks the fence misses the person who walks in with a borrowed badge. A good guard also notices that the same badge was used in two buildings at once, or that someone is suddenly opening the head teacher’s office. ITDR is that second kind of guard.</p>')}
''', kw=['ITDR', 'identity threat detection and response', 'session hijack', 'cookie replay', 'HAR file', 'Okta support breach 2023', 'BeyondTrust', 'svc_network_backup'])

K.lesson('signals', 'The signals worth watching', f'''
{talk('Good identity detections watch a small set of strong signals. Sign in signals: impossible travel, new country or network, many failures then a success, MFA prompts denied again and again. Session and token signals: the same session from a new address, tokens used after a password reset, refresh tokens from a new device. Admin signals: a new admin, a new federation trust or domain, new credentials added to an app or service principal, consent to a risky app, MFA methods changed for someone else. The program shows impossible travel. The animation replays the 2023 case so you can see which control stops which step.')}
{run('travel')}
{viz('ztitdr')}
{detect([
    ['Impossible travel or new country', 'IdP sign in logs', 'Step up, then confirm with the user'],
    ['Many denied MFA prompts', 'IdP MFA logs', 'Block pushes, call the user on a known number'],
    ['Same session from a new network', 'IdP session logs, proxy logs', 'Revoke the session and tokens'],
    ['New admin or role assignment', 'IdP and cloud audit logs', 'Confirm with the owner, remove if unknown'],
    ['New federation trust or verified domain', 'Directory audit logs', 'Treat as critical, roll back at once'],
    ['New secret or certificate on an app', 'App registration audit logs', 'Check owner, rotate, review its permissions']])}
''', kw=['impossible travel', 'MFA fatigue', 'session replay', 'token replay', 'new admin', 'federation trust', 'service principal credentials', 'consent grant', 'sign in logs'])

K.lesson('respond', 'Responding fast with shared signals', f'''
{talk('Detecting is half the job. Response must be quick and practised. Revoke sessions and refresh tokens, not just the password, because a stolen cookie survives a password change in many apps. Disable new suspicious accounts, roll back admin changes and federation settings, and check what the identity touched. Shared signals help here. The OpenID Foundation finalised the Shared Signals Framework 1.0, CAEP 1.0 and RISC 1.0 on 16 September 2025. With them, an identity provider can tell every connected app “this session is revoked” or “this account is compromised” in near real time, and apps can tell the identity provider about risk they see.')}
{flow('A practised playbook for a stolen session', [
    ('Detection', 'Analyst', 'Alert: same session, new network'),
    ('Analyst', 'Identity provider', 'Revoke all sessions and refresh tokens of the user'),
    ('Identity provider', 'Apps', 'CAEP session revoked event to every connected app'),
    ('Analyst', 'Audit logs', 'List every change made by that session'),
    ('Analyst', 'Directory', 'Disable new accounts, remove new roles, roll back trusts'),
    ('Team', 'Lessons', 'Close the gap, such as checks on API calls too')])}
{poly('revoke', 'Which tokens survive a password reset?', py=r"""
tokens = [
    {"kind": "session cookie", "issued": 100, "bound_to_device": False},
    {"kind": "refresh token", "issued": 120, "bound_to_device": True},
    {"kind": "access token", "issued": 190, "bound_to_device": False},
]
reset_at, revoke_all = 150, False

for t in tokens:
    if revoke_all or t["issued"] >= reset_at:
        state = "valid (new or reissued)" if t["issued"] >= reset_at else "revoked"
    else:
        state = "STILL VALID: revoke it"
    print(f"{t['kind']:15} issued {t['issued']}: {state}")
""", js=r"""
const tokens = [
  { kind: "session cookie", issued: 100, boundToDevice: false },
  { kind: "refresh token", issued: 120, boundToDevice: true },
  { kind: "access token", issued: 190, boundToDevice: false },
];
const resetAt = 150, revokeAll = false;

for (const t of tokens) {
  let state;
  if (revokeAll || t.issued >= resetAt) {
    state = t.issued >= resetAt ? "valid (new or reissued)" : "revoked";
  } else {
    state = "STILL VALID: revoke it";
  }
  console.log(`${t.kind.padEnd(15)} issued ${t.issued}: ${state}`);
}
""", ts=r"""
type Tok = { kind: string; issued: number; boundToDevice: boolean };
const tokens: Tok[] = [
  { kind: "session cookie", issued: 100, boundToDevice: false },
  { kind: "refresh token", issued: 120, boundToDevice: true },
  { kind: "access token", issued: 190, boundToDevice: false },
];
const resetAt = 150;
const revokeAll: boolean = false;

for (const t of tokens) {
  let state: string;
  if (revokeAll || t.issued >= resetAt) {
    state = t.issued >= resetAt ? "valid (new or reissued)" : "revoked";
  } else {
    state = "STILL VALID: revoke it";
  }
  console.log(`${t.kind.padEnd(15)} issued ${t.issued}: ${state}`);
}
""")}
{note('Change revoke_all to True and run again. A password reset on its own leaves older sessions alive in many systems. Always revoke sessions and refresh tokens too.', 'warn')}
''', kw=['identity incident response', 'revoke sessions', 'refresh token revocation', 'Shared Signals Framework', 'CAEP', 'RISC', 'playbook'])

K.lesson('tools', 'Where ITDR lives', f'''
{talk('Identity providers have built in risk detection, such as Microsoft Entra ID Protection and Okta ThreatInsight. Directory focused tools watch Active Directory for risky changes. A SIEM joins identity logs with endpoint and cloud logs, so you can follow one person across systems. Whatever the tools, keep the basics: send every identity log to the SIEM, keep it long enough to look back months, protect the logs from the admins they watch, and test detections on purpose in a lab.')}
{controls([
    ['Built in IdP risk', 'Scores each sign in and user, triggers step up or block', 'Entra ID Protection, Okta ThreatInsight'],
    ['SIEM with identity logs', 'Joins sign ins, admin changes and endpoint data', 'Security operations centre'],
    ['Session and token revocation', 'One click to end every session of a user', 'IdP admin, SOAR playbook'],
    ['Shared signals', 'Push revocations and risk to apps in near real time', 'SSF, CAEP, RISC'],
    ['Detection testing', 'Rehearse alerts with safe test accounts', 'Lab tenant, purple team']])}
{ladder(
    '<p>A guard who notices odd badge use.</p>',
    '<p>Strong signals: impossible travel, MFA fatigue, new admins.</p>',
    '<p>Session revocation, shared signals, playbooks.</p>',
    '<p>Detection engineering across IdP, cloud and SaaS logs.</p>')}
{see('cyber-security', 'cy-siem', 'SIEM', 'How security logs are collected and searched.')}
''', kw=['Entra ID Protection', 'Okta ThreatInsight', 'SIEM', 'SOAR', 'log retention', 'detection testing'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: attackers log in. Okta support case (Oct 2023): a replayed session cookie.',
    '<b>Signals</b>: impossible travel, MFA fatigue, session replay, new admins, trusts and app secrets.',
    '<b>Respond</b>: revoke sessions and refresh tokens, roll back changes, push CAEP events (SSF 1.0, Sep 2025).',
    '<b>Tools</b>: IdP risk, SIEM, playbooks, tested detections.'],
    'Detection 1.2: lessons from real identity breaches.')}
{grow('Explain the gate guard.', 'Write one identity detection.', 'Run an identity incident.')}
{files('Two tasks: impossible travel and a revocation checklist.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does ITDR watch?', ['Printers', 'Identity systems: sign ins, tokens, admin changes, trusts', 'Only email', 'Only firewalls'], 1, 'Identity.', 'Attackers log in.')
K.quiz('e', 'In the 2023 Okta support case, what leaked?', ['A password list', 'A session cookie inside a browser log file', 'A hardware key', 'Source code'], 1, 'HAR file.', 'Replayed within 30 minutes.')
K.quiz('e', 'Impossible travel means', ['A long flight', 'Two sign ins too far apart for the time between them', 'A holiday', 'A VPN'], 1, 'Speed.', 'Check the speed needed.')
K.quiz('m', 'Why did the attacker switch to the admin API?', ['It was faster', 'The device policy covered the console but not API calls', 'The API was down', 'For fun'], 1, 'Gap.', 'Check APIs too.')
K.quiz('m', 'After a stolen session, you must revoke', ['Only the password', 'Sessions and refresh tokens as well', 'Nothing', 'The laptop'], 1, 'Tokens survive.', 'Then reset.')
K.quiz('m', 'A new federation trust nobody asked for is', ['Low risk', 'Critical: it can let outsiders mint sign ins', 'Normal', 'A backup'], 1, 'Critical.', 'Roll back at once.')
K.quiz('m', 'CAEP lets an IdP', ['Send email', 'Tell apps a session was revoked in near real time', 'Encrypt disks', 'Store passwords'], 1, 'Shared signals.', 'SSF 1.0, September 2025.')
K.quiz('h', 'Which three specs did the OpenID Foundation finalise on 16 Sep 2025?', ['OAuth, SAML, LDAP', 'Shared Signals Framework 1.0, CAEP 1.0, RISC 1.0', 'FIDO2, U2F, UAF', 'SCIM, SPIFFE, OPA'], 1, 'SSF family.', 'Real time identity security.')
K.quiz('h', 'A good place to keep identity logs is', ['On the IdP only', 'In a SIEM protected from the admins they watch, kept for months', 'Nowhere', 'On a USB stick'], 1, 'Protected and long.', 'Look back after the fact.')
K.quiz('h', 'An app suddenly gets a new client secret at 3 a.m. You should', ['Ignore it', 'Check the owner, rotate it and review the app’s permissions', 'Delete all apps', 'Restart'], 1, 'App credentials.', 'A common persistence step.')
K.quiz('x', 'Interview: design ITDR for a company on one IdP and two clouds.', ['Buy a tool and wait', 'Send IdP and cloud audit logs to a SIEM, detect travel, MFA fatigue, session replay, new admins, trusts and app secrets, practise a revoke-all playbook, push CAEP to apps, test detections in a lab', 'Turn off logs', 'Only watch the firewall'], 1, 'Logs, detections, playbooks.', 'And tests.')

K.calc('e', 'An attacker replayed the cookie within 30 minutes. How many seconds?', '1800', 'Times 60.', ['30 &times; 60.', 'Seconds.', eq('1800')], check=1800)
K.calc('e', 'Detected 2 October, confirmed by Okta 19 October. Days between?', '17', 'Subtract.', ['19 - 2.', 'Days.', eq('17')], check=17)
K.calc('m', 'Two sign ins 2400 km apart, 40 minutes apart. Speed in km/h?', '3600', 'Distance over hours.', ['40 min = 2/3 h.', '2400 / (2/3).', eq('3600 km/h')], check=3600)
K.calc('m', 'A jet flies about 900 km/h. How many times faster is 3600 km/h?', '4', 'Divide.', ['3600 / 900.', 'Times.', eq('4')], check=4)
K.calc('h', '20 denied MFA prompts in 10 minutes. Prompts per minute?', '2', 'Divide.', ['20 / 10.', 'Per minute.', eq('2')], check=2)
K.calc('h', 'Logs kept 180 days. You find a breach that began 7 months ago (30 days each). How many days of evidence are missing?', '30', 'Compare.', ['7 &times; 30 = 210.', '210 - 180.', eq('30 days')], check=30)

K.assign('travel', 'e', 'Impossible travel',
         '<p>Write <code>impossible(km, minutes, limit=900)</code>. Return True if the speed in km per hour is above limit. If minutes is 0, return True when km is above 0.</p>',
         '''
def impossible(km, minutes, limit=900):
    # your code here
    pass
''', [('impossible(2400, 40)', True), ('impossible(300, 60)', False), ('impossible(5, 0)', True), ('impossible(0, 0)', False)],
         '''
def impossible(km, minutes, limit=900):
    if minutes == 0:
        return km > 0
    return km / (minutes / 60) > limit
''', 'Speed equals distance over hours.', '<p>Real tools also ignore known VPN exits and company proxies to cut false alarms.</p>')
K.assign('revokelist', 'm', 'Which tokens to revoke',
         '<p>Write <code>to_revoke(tokens, reset_at)</code>. tokens is a list of dicts with kind and issued. Return a list of kinds issued before reset_at, in the same order.</p>',
         '''
def to_revoke(tokens, reset_at):
    # your code here
    pass
''', [('to_revoke([{"kind": "cookie", "issued": 1}, {"kind": "access", "issued": 9}], 5)', ['cookie']), ('to_revoke([], 5)', []), ('to_revoke([{"kind": "a", "issued": 1}, {"kind": "b", "issued": 2}], 3)', ['a', 'b'])],
         '''
def to_revoke(tokens, reset_at):
    return [t["kind"] for t in tokens if t["issued"] < reset_at]
''', 'Filter by time.', '<p>In practice, revoke them all and let the user sign in again.</p>')

K.must('ITDR', 'Detection and response focused on identity systems. Attackers log in rather than break in.')
K.must('Real case', 'Okta support (Oct 2023): session cookie in a HAR file replayed in 30 minutes. Console blocked by device policy, API not. Backdoor account disabled.')
K.must('Signals', 'Impossible travel, MFA fatigue, session replay, new admins, new federation trusts or domains, new app secrets, risky consent.')
K.must('Response', 'Revoke sessions and refresh tokens, roll back changes, push CAEP events. SSF 1.0, CAEP 1.0, RISC 1.0 final on 16 Sep 2025.')
K.must('Basics', 'All identity logs to a SIEM, long retention, logs protected from admins, detections tested in a lab.')

T = K.topic(
    slug='zt-itdr', topic='zt-itdr', step=(1, 'Detect and learn', 'zt-d1', 'Catching identity attacks and learning from real breaches.', 'Detection and careers'),
    title='Identity threat detection and response: signals, sessions and shared signals', short='ITDR', badge='1.1', minutes=45,
    lead='Why identity needs its own detection (the Okta support case, 2023), the strongest sign in, session and admin signals, fast response with session revocation and CAEP, and where ITDR tools live.',
    desc='ITDR, identity threat detection and response, impossible travel, MFA fatigue, session replay, token theft, admin changes, federation trust, Shared Signals Framework, CAEP, RISC, Entra ID Protection, Okta ThreatInsight, SIEM',
    summary='Identity signals, session revocation and shared signals.',
    keywords=['ITDR', 'detection', 'sessions', 'CAEP', 'SIEM'],
    recap='<p>Watch the badges, not only the fence, and when one is stolen, cancel every copy at once.</p>',
    added='2026-12-08')
