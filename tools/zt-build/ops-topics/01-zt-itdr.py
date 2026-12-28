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
<h3>The guard at the fence and the one with the good memory</h3>
<p>At a factory there are two guards. The first walks along the fence. If somebody climbs over it, they raise the alarm. On this day nobody climbs over it. Somebody comes through the gate with a genuine badge that they found in a bus.</p>
<p>The second guard sits inside. They see the badge of Mr Shah at the gate, and they remember that Mr Shah went into the laboratory ten minutes ago. Nobody can be in two places at once. They reach for the telephone.</p>
{scene('the school gate guard', '<p>A guard who only checks the fence misses the person who walks in with a borrowed badge. A good guard also notices that the same badge was used in two buildings at once, or that someone is suddenly opening the head teacher’s office. ITDR is that second kind of guard.</p>')}
<p>Firewalls and virus scanners are the first guard. They look for something that breaks in. But today most attackers do not break in. They log in. For the first guard a login with a stolen password is a completely ordinary login.</p>
<p>For the second guard there is a name: identity threat detection and response, ITDR. It looks at logins, sessions, new administrators and changed settings, and it asks: &ldquo;Does this suit this person?&rdquo;</p>
<h3>Thirty minutes</h3>
{case('Okta support system and BeyondTrust', '2 October 2023, Okta confirmed on 19 October 2023', 'A session cookie inside a support upload was replayed from a VPN address. A device policy blocked the admin console, but admin API calls worked, and the attacker created a backdoor account named svc_network_backup.', 'Strip secrets from support files, apply the same checks to API calls as to consoles, and alert on new admin-like accounts. BeyondTrust disabled the account before it was used.')}
<p>This story is worth reading slowly, since it contains almost everything. An administrator had a problem, and the support asked for a recording from the browser. That is quite normal. The recording contained a cookie, and the cookie was a valid session. The attackers were already sitting in the support system and reading along. Not even half an hour later they used it.</p>
<p>BeyondTrust had a rule: only from a managed device may one go to the administration page. The attackers failed at this. But the same functions can also be called by programs, through an interface, and there nobody asked about the device. They got through there and created an account whose name sounded like a harmless backup service.</p>
<p>And here the second guard caught them. A new account with such rights, created in this way, at this moment, did not fit. On the same day it was gone. The company then told Okta that something must be wrong there. It took until 19 October for this to be confirmed.</p>
{risk('Admin consoles, identity provider settings, federation trusts and every app that trusts the identity provider.')}
<p>You see that no single wall would have been enough. The session was genuine, the second factor had been passed long before. What helped was that somebody was watching what happened after the login.</p>
<h3>What the two guards say to each other</h3>
<p>The two guards should not work separately. Let us take a morning. The first guard, the protection program on Ana&rsquo;s laptop, notices a strange process at 10:14 and stops it. It writes a line and is satisfied. The second guard sees at 10:31 that Ana&rsquo;s session is suddenly being used from a different network. That could be a train journey.</p>
<p>On their own both are small matters. Together they are a story: a malicious program took the cookie at 10:14, before it was stopped, and at 10:31 somebody is using it. Whoever has both lines on one screen reacts at 10:32. Whoever has them in two systems with two teams puts the story together three weeks later.</p>
<p>This is why the logs belong in one place, and why the name of the person must be the same everywhere. If Ana is called &ldquo;ana.rao&rdquo; in one system, &ldquo;arao&rdquo; in the next and &ldquo;u4711&rdquo; in the third, then nobody finds the connection.</p>
''', kw=['ITDR', 'identity threat detection and response', 'session hijack', 'cookie replay', 'HAR file', 'Okta support breach 2023', 'BeyondTrust', 'svc_network_backup'])

K.lesson('signals', 'The signals worth watching', f'''
<h3>Few signals, but strong ones</h3>
<p>A large company has millions of logins a day. Nobody can look at them all, and a program that reports everything unusual reports ten thousand things a day. So one looks for signals that are rare and nearly always mean something.</p>
<p>They fall into three groups. The first concerns the login: where from, how often, with which device. The second concerns the session: the same cookie suddenly from somewhere else. The third concerns power: somebody becomes an administrator, somebody changes how logins are checked.</p>
<p>The third group is the most valuable. An employee travels, and so there are many false alarms in the first group. But how often does somebody in your company add a new trusted identity provider? Perhaps once in three years. If it happens on Sunday night, you do not need any statistics.</p>
<h3>Quicker than an aeroplane</h3>
{run('travel')}
<p>The program calculates the best known signal of all. At 9:00 somebody logs in in Mumbai, at 9:40 in Kuala Lumpur. That is 3,598 kilometres. For this one would have to fly at 5,397 km/h, and a passenger aeroplane manages about 900. So it was not the same person, or at least not the same body.</p>
<p>The signal is good, but not perfect. If Ana uses a VPN, she can appear to be in Frankfurt while sitting in Pune. A phone in the mobile network is sometimes assigned to a city 500 kilometres away. So the right answer is usually not to block her at once but to demand a fresh proof. If it was Ana, that costs her two seconds.</p>
{viz('ztitdr')}
<p>The animation lets you replay the case from the previous lesson. In the first version everything is as it was in 2023: the page is protected, the interface is not, and detection finds the new account. Then switch on the same check for the interface as well. The attackers now get nowhere. In the third version you switch off both, and the hidden account stays. Nobody will find it for months, because it looks like a backup service.</p>
{detect([
    ['Impossible travel or new country', 'IdP sign in logs', 'Step up, then confirm with the user'],
    ['Many denied MFA prompts', 'IdP MFA logs', 'Block pushes, call the user on a known number'],
    ['Same session from a new network', 'IdP session logs, proxy logs', 'Revoke the session and tokens'],
    ['New admin or role assignment', 'IdP and cloud audit logs', 'Confirm with the owner, remove if unknown'],
    ['New federation trust or verified domain', 'Directory audit logs', 'Treat as critical, roll back at once'],
    ['New secret or certificate on an app', 'App registration audit logs', 'Check owner, rotate, review its permissions']])}
<p>Take a closer look at the second line. Many refused requests are not a success of the protection. They are a cry for help. Somebody has this person&rsquo;s password, and at this moment is trying the second lock. Call on a number that you know, and not by a message in the chat, because perhaps the attacker is reading that too.</p>
<p>And at the last line: a second password on an existing app is the most inconspicuous way of coming back. Everything goes on running, the owner does not notice anything. You remember this from the chapter on OAuth security.</p>
<h3>Counting a burst of refusals</h3>
<p>Let us build a detection for tired people by hand. The log shows for Ben: 23:02 refused, 23:03 refused, 23:03 refused, 23:05 refused, 23:06 accepted.</p>
<p>The rule could be: at least three refusals within ten minutes. For Ben it strikes at 23:03 already, so before the fatal &ldquo;Yes&rdquo;. This is the point: a rule that only reports after the acceptance comes too late.</p>
<p>How often would it be wrong? You look at last month. With 400 people it struck 9 times. Seven times somebody had bought a new phone and pressed the wrong button. Twice it was serious. So seven false alarms a month for two real ones, that is a proportion with which one can live.</p>
<p>With &ldquo;at least two&rdquo; there would have been 60 false ones. With &ldquo;at least five&rdquo; one of the two real ones would have been missed. You see that a threshold is not a matter of feeling. You try it out on the past, write down the numbers, and choose with your eyes open.</p>
''', kw=['impossible travel', 'MFA fatigue', 'session replay', 'token replay', 'new admin', 'federation trust', 'service principal credentials', 'consent grant', 'sign in logs'])

K.lesson('respond', 'Responding fast with shared signals', f'''
<h3>The new lock does not throw anybody out</h3>
<p>Somebody has got into your flat with a stolen key. You have the lock changed. Excellent. Only the burglar is still sitting in the living room.</p>
<p>This is the most frequent mistake after a stolen identity. One changes the password and believes that is that. But the attacker does not need the password any more. They have a session.</p>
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
<p>The program makes this visible. The password was changed at time 150. The cookie comes from 100 and the refresh token from 120. Both are older, and both are still valid. The third token was issued at 190, after the change. Is it harmless? Think about where it could have come from: possibly it was fetched with the old refresh token, which is still working. In that case it belongs to the attacker.</p>
{note('Change revoke_all to True and run again. A password reset on its own leaves older sessions alive in many systems. Always revoke sessions and refresh tokens too.', 'warn')}
<h3>A plan for the bad hour</h3>
<p>In an emergency nobody thinks clearly. So there is a plan that has been written down beforehand and practised.</p>
{flow('A practised playbook for a stolen session', [
    ('Detection', 'Analyst', 'Alert: same session, new network'),
    ('Analyst', 'Identity provider', 'Revoke all sessions and refresh tokens of the user'),
    ('Identity provider', 'Apps', 'CAEP session revoked event to every connected app'),
    ('Analyst', 'Audit logs', 'List every change made by that session'),
    ('Analyst', 'Directory', 'Disable new accounts, remove new roles, roll back trusts'),
    ('Team', 'Lessons', 'Close the gap, such as checks on API calls too')])}
<p>The order is not chance. First end all sessions, so that the bleeding stops. Then the applications have to learn of it. Only after that does one investigate. Many people do it the other way round, because they want to understand first what happened, and in the meantime the attacker carries on working.</p>
<p>Then the question comes: what did they do? Go through the log for this session, line by line. Did they create accounts? Give rights? Add a key to an app? Set up a rule in the mailbox that forwards messages? Each of these is a back door. If you overlook a single one, they will be back in a week, and you will be wondering how.</p>
<p>And at the very end, when everything is calm: what do we change so that it does not happen again? At BeyondTrust the answer was clear: apply the same check to the interface as to the page.</p>
<h3>The telephone chain</h3>
<p>One person can be logged in to forty applications. Nobody can end forty sessions by hand while the clock is ticking. With shared signals, whose standards were completed on 16 September 2025, the identity provider sends one message, and all connected applications hear it. It works in the other direction as well: if one application notices something strange, it tells the identity provider, and all the others benefit from it.</p>
<p>Ask with new applications whether they understand these messages. In December 2026 many do not yet. But the question itself makes manufacturers do something about it.</p>
''', kw=['identity incident response', 'revoke sessions', 'refresh token revocation', 'Shared Signals Framework', 'CAEP', 'RISC', 'playbook'])

K.lesson('tools', 'Where ITDR lives', f'''
<h3>Where the second guard sits</h3>
<p>You probably already own a part of it. The large identity providers judge every login themselves. They have an advantage that you can never have: they see logins at thousands of companies. If an address has just attacked fifty others, they know it before it comes to you. Switch this on, and look at the results.</p>
<p>The second place is the SIEM, a system in which the logs from everywhere come together. Only there can you follow a story across several systems: the login at the identity provider, two minutes later a new key in the cloud, ten minutes later a large download from the database. Each system on its own sees something harmless.</p>
{controls([
    ['Built in IdP risk', 'Scores each sign in and user, triggers step up or block', 'Entra ID Protection, Okta ThreatInsight'],
    ['SIEM with identity logs', 'Joins sign ins, admin changes and endpoint data', 'Security operations centre'],
    ['Session and token revocation', 'One click to end every session of a user', 'IdP admin, SOAR playbook'],
    ['Shared signals', 'Push revocations and risk to apps in near real time', 'SSF, CAEP, RISC'],
    ['Detection testing', 'Rehearse alerts with safe test accounts', 'Lab tenant, purple team']])}
<h3>Four habits that cost little</h3>
<p>Collect everything that has to do with identity, and keep it for a long time, preferably a year. Many break-ins are discovered only after months. If the log goes back only 30 days, then you will know that somebody was there but never what they did.</p>
<p>Keep the logs in a place that the administrators cannot change. Whoever becomes an administrator would otherwise delete their traces first.</p>
<p>Write beside each alarm what is to be done. An alarm at three in the morning without instructions is only noise.</p>
<p>And test it. Once a month let a colleague do something suspicious on purpose with a test account: log in from another country, refuse ten push messages, create an administrator. Then look at the clock. How long does it take before somebody calls? With most teams the answer the first time is: nobody called. This is the best discovery that you can make on a quiet Tuesday.</p>
<h3>The first detection for a small team</h3>
<p>You do not have to buy anything in order to begin. Here is a start that a single person can manage in two days.</p>
<p>Day one: at the identity provider you switch on the built-in risk detection and set it so that a risky login demands a fresh second factor. Then you set up three notifications to a mailbox that two people read: somebody has become an administrator, somebody has created an app with powerful rights, somebody has changed a setting for logins.</p>
<p>Day two: you write one page. How do I end all sessions of a person? How do I block an app? Whom do I call, with a telephone number and not only a link in the chat? Print it out, because in an emergency you may not be able to log in yourself.</p>
<p>Then test all three notifications with a test account. One of them will not arrive. It always is like that. You put it right, and from now on you are further than many companies ten times your size.</p>
{ladder(
    '<p>A guard who notices odd badge use.</p>',
    '<p>Strong signals: impossible travel, MFA fatigue, new admins.</p>',
    '<p>Session revocation, shared signals, playbooks.</p>',
    '<p>Detection engineering across IdP, cloud and SaaS logs.</p>')}
<p>A wrong belief: &ldquo;We are too small, nobody attacks us.&rdquo; Attackers with stolen passwords do not choose. A program tries out all of them. For a small company three things are enough to begin with: the built-in risk detection of the identity provider switched on, a message for each new administrator, and a page on which it says how to end all sessions of a person.</p>
{see('cyber-security', 'cy-siem', 'SIEM', 'How security logs are collected and searched.')}
''', kw=['Entra ID Protection', 'Okta ThreatInsight', 'SIEM', 'SOAR', 'log retention', 'detection testing'])

K.lesson('recap', 'Chapter summary', f'''
<p>Attackers log in, and therefore somebody has to watch what happens at and after the login. Few strong signals are enough: impossible journeys, many refused requests, a session from a new place, new administrators, new trusts and new keys on apps. At BeyondTrust a stolen cookie was used within half an hour, and detection found the hidden account. After a theft all sessions and refresh tokens are ended first, then the back doors are looked for. Shared signals carry the message to all applications. Keep logs for a long time, protect them, and test your alarms.</p>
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
