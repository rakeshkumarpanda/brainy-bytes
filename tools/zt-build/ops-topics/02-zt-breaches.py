# Detection 1.2: lessons from real identity breaches. Checked against: Colonial Pipeline (May 2021, legacy VPN account
# without MFA, password found in a leak, CEO testimony June 2021), Uber (September 2022, contractor credentials, MFA push
# fatigue, admin credentials in a PowerShell script), MGM Resorts (September 2023, help desk social engineering, about
# 100 million dollars impact in its October 2023 filing), Storm-0558 (2023, forged tokens with a stolen Microsoft
# consumer signing key, about 25 organisations, found by the US State Department through mail access logs, US Cyber
# Safety Review Board report 2 April 2024), Change Healthcare (entry 12 February 2024, ransomware 21 February 2024,
# Citrix portal without MFA, Senate testimony 1 May 2024, HHS figure of about 190 million people), and Snowflake
# customer accounts (Mandiant, 10 June 2024, about 165 organisations). Defence only: what went wrong and what stops it.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, controls, detect

chapter('zt-breaches')
K = Kit()

K.code('pattern', r'''
# Six breaches, the way in, and the control that would have stopped it
breaches = {
    "Colonial Pipeline 2021": ("old VPN account, no MFA", "MFA on all remote access"),
    "Uber 2022": ("MFA push fatigue", "number matching or passkeys"),
    "MGM Resorts 2023": ("help desk reset by phone", "strong caller checks"),
    "Storm-0558 2023": ("forged tokens from a stolen key", "keys in HSMs, strict token checks"),
    "Change Healthcare 2024": ("portal with no MFA", "MFA on all remote access"),
    "Snowflake customers 2024": ("infostealer passwords, no MFA", "MFA and network policy"),
}
fixes = {}
for name, (way_in, fix) in breaches.items():
    print(f"{name:26} in by: {way_in}")
    fixes[fix] = fixes.get(fix, 0) + 1
print("most common fix:", max(fixes, key=fixes.get))
''')

K.lesson('why', 'Why study other people’s breaches', f'''
{talk('Pilots study crash reports so the same mistake never happens twice. Security teams should do the same. When you line up the big breaches of recent years, a pattern jumps out: almost every one started with an identity. An old account without MFA, a tired user tapping approve, a help desk that reset a login for a stranger, a forged token, a password stolen years ago. The attackers were not wizards. They found the identity door that nobody was watching. This chapter walks through six cases and the control that would have stopped each at the first step.')}
{scene('the crash report', '<p>When a plane has a problem, investigators write a report that every airline reads. The goal is not blame. The goal is that every pilot learns from one pilot’s bad day. Breach reports are crash reports for security teams.</p>')}
{run('pattern')}
''', kw=['breach lessons', 'post incident review', 'identity breaches', 'pattern', 'lessons learned'])

K.lesson('cases', 'Six cases, step by step', f'''
{talk('Pick each breach in the animation and step through how the attackers got in, what they did inside and the damage. Notice the first box every time. Then read the short cases below. Each line names the date and the public source, so you can read the full story yourself.')}
{viz('ztbreach')}
{case('Colonial Pipeline', 'May 2021', 'An old VPN account with no MFA. Its password had appeared in a leak. Ransomware followed and the pipeline was shut for several days.', 'Remove unused accounts and require MFA on every remote access path.')}
{case('Uber', 'September 2022', 'A contractor’s password was bought, then MFA pushes were sent again and again until one was approved. Admin secrets were found in a script on a file share.', 'Number matching or passkeys, and secrets kept in a vault, never in scripts.')}
{case('MGM Resorts', 'September 2023', 'Attackers phoned the help desk pretending to be an employee and got a login reset. They reached identity provider admin rights and launched ransomware. MGM estimated about 100 million dollars of impact.', 'Strong identity checks for every help desk reset, especially for admins.')}
{case('Storm-0558', '2023, US Cyber Safety Review Board report 2 April 2024', 'A stolen Microsoft consumer signing key was used to forge tokens that Exchange Online accepted. Mail at about 25 organisations was read. The US State Department spotted it through mail access logs.', 'Signing keys in hardware, strict token validation by key and audience, and rich audit logs for every customer.')}
{case('Change Healthcare', 'Entry 12 February 2024, ransomware 21 February 2024', 'Stolen credentials on a Citrix remote access portal without MFA. Nine days inside, then ransomware. About 190 million people affected.', 'Phishing resistant MFA on every remote access path, with an inventory to find them all.')}
{case('Snowflake customer accounts', 'Mandiant report 10 June 2024', 'Passwords stolen by infostealer malware, some years old, on accounts without MFA or network allow lists. Data was stolen at about 165 organisations.', 'MFA and network policy on data platforms, and rotation of credentials seen in infostealer logs.')}
''', kw=['Colonial Pipeline', 'Uber 2022', 'MGM Resorts', 'Scattered Spider', 'Storm-0558', 'CSRB', 'Change Healthcare', 'Snowflake', 'UNC5537', 'MFA fatigue', 'help desk social engineering'])

K.lesson('dwell', 'Time inside: why detection speed matters', f'''
{talk('In many cases the attackers were inside for days before the damage. At Change Healthcare it was nine days between the first login and the ransomware. Every one of those days was a chance to notice a strange login, a new admin or a big data transfer. The program counts the days. The shorter the time from entry to detection, the smaller the damage. That is why the last chapter on identity detection matters so much.')}
{poly('dwell', 'Days from the first login to the damage', py=r"""
from datetime import date

entry = date(2024, 2, 12)
ransomware = date(2024, 2, 21)
days = (ransomware - entry).days
print("Change Healthcare: entry", entry.isoformat(), "ransomware", ransomware.isoformat())
print("days inside before damage:", days)
for caught_on in (1, 3, 9):
    print(f"caught on day {caught_on}: {days - caught_on} days of warning left")
""", js=r"""
const entry = Date.UTC(2024, 1, 12);
const ransomware = Date.UTC(2024, 1, 21);
const days = Math.round((ransomware - entry) / 86400000);
const iso = (t) => new Date(t).toISOString().slice(0, 10);
console.log("Change Healthcare: entry", iso(entry), "ransomware", iso(ransomware));
console.log("days inside before damage:", days);
for (const caughtOn of [1, 3, 9]) {
  console.log(`caught on day ${caughtOn}: ${days - caughtOn} days of warning left`);
}
""", ts=r"""
const entry: number = Date.UTC(2024, 1, 12);
const ransomware: number = Date.UTC(2024, 1, 21);
const days: number = Math.round((ransomware - entry) / 86400000);
const iso = (t: number): string => new Date(t).toISOString().slice(0, 10);
console.log("Change Healthcare: entry", iso(entry), "ransomware", iso(ransomware));
console.log("days inside before damage:", days);
for (const caughtOn of [1, 3, 9]) {
  console.log(`caught on day ${caughtOn}: ${days - caughtOn} days of warning left`);
}
""")}
{note('JavaScript months start at 0, so February is 1. Python’s date uses 2 for February. Small details like this cause real bugs.', 'tip')}
''', kw=['dwell time', 'time to detect', 'days inside', 'Change Healthcare timeline'])

K.lesson('fixes', 'The fixes, ranked', f'''
{talk('Put the six cases side by side and the fixes repeat. Phishing resistant MFA on every remote path would have stopped three of them at the door. Strong help desk checks would have stopped one. Protecting signing keys and checking tokens strictly would have stopped another. Removing old accounts and moving secrets out of scripts cut the rest. None of these is new or expensive compared with the damage. The hard part is doing them everywhere, with no forgotten corners.')}
{controls([
    ['Phishing resistant MFA everywhere', 'Stops stolen passwords and push fatigue at the door', 'IdP, VPN, remote portals, data platforms'],
    ['Help desk verification', 'No reset without strong proof, extra care for admins', 'Service desk process'],
    ['Account hygiene', 'Remove unused and old accounts quickly', 'Identity governance'],
    ['Secrets in a vault', 'No passwords or keys in scripts and shares', 'Secrets manager, code scanning'],
    ['Key protection and token checks', 'Keys in HSMs, validate issuer, key and audience', 'IdP and every API'],
    ['Identity detection', 'Catch the days between entry and damage', 'SIEM, ITDR']])}
{table(['Breach', 'Way in', 'Fix at step 1'], [
    ['Colonial 2021', 'Old VPN account, no MFA', 'MFA on remote access, remove old accounts'],
    ['Uber 2022', 'Push fatigue', 'Number matching or passkeys'],
    ['MGM 2023', 'Help desk call', 'Strong caller checks'],
    ['Storm-0558 2023', 'Forged tokens', 'Key protection, strict validation'],
    ['Change Healthcare 2024', 'Portal without MFA', 'MFA on remote access'],
    ['Snowflake customers 2024', 'Old passwords, no MFA', 'MFA, network policy, rotation']])}
{see('zero-trust', 'zt-itdr', 'Identity threat detection', 'How to catch the days in between.')}
''', kw=['phishing resistant MFA', 'help desk verification', 'account hygiene', 'secrets vault', 'key protection', 'token validation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: breach reports are crash reports. Almost every big breach started with an identity.',
    '<b>Cases</b>: Colonial, Uber, MGM, Storm-0558, Change Healthcare, Snowflake customers.',
    '<b>Time inside</b>: nine days at Change Healthcare. Detection speed shrinks damage.',
    '<b>Fixes</b>: phishing resistant MFA everywhere, help desk checks, account hygiene, vaults, key protection.'],
    'Detection 2.1: digital identity wallets.')}
{ladder(
    '<p>Learn from someone else’s bad day.</p>',
    '<p>Six cases and their ways in.</p>',
    '<p>Mapping each case to controls and detections.</p>',
    '<p>Running blameless reviews and sharing lessons across teams.</p>')}
{grow('Explain the crash report.', 'Match a breach to its fix.', 'Lead a post incident review.')}
{files('Two tasks: map a breach to its fix and count days inside.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Most of the big breaches here started with', ['A broken firewall', 'An identity: a password, a push, a reset or a token', 'A flood', 'A power cut'], 1, 'Identity.', 'Attackers log in.')
K.quiz('e', 'Colonial Pipeline (2021) was entered through', ['Wi-Fi', 'An old VPN account with no MFA', 'A USB', 'A phone app'], 1, 'Old account.', 'Password from a leak.')
K.quiz('e', 'MGM (2023) attackers got in by', ['A zero day', 'Calling the help desk to reset a login', 'Breaking a window', 'Email only'], 1, 'Help desk.', 'Social engineering.')
K.quiz('m', 'Uber (2022) attackers got past MFA by', ['Breaking crypto', 'Sending push prompts again and again until one was approved', 'Stealing a key', 'Guessing'], 1, 'Fatigue.', 'Number matching or passkeys stop it.')
K.quiz('m', 'Storm-0558 (2023) used', ['Passwords', 'Forged tokens signed with a stolen Microsoft key', 'A help desk call', 'SIM swap'], 1, 'Forged tokens.', 'CSRB report, 2 April 2024.')
K.quiz('m', 'How was Storm-0558 first spotted?', ['By luck', 'The US State Department noticed odd mail access in its audit logs', 'A news story', 'A ransom note'], 1, 'Logs.', 'Rich logging matters.')
K.quiz('m', 'Days between entry and ransomware at Change Healthcare?', ['1', '9', '30', '365'], 1, '12 to 21 February 2024.', 'Nine days to detect.')
K.quiz('h', 'Which single fix appears most often across the six cases?', ['Bigger firewalls', 'Phishing resistant MFA on every remote path', 'More antivirus', 'Longer passwords'], 1, 'MFA everywhere.', 'Three of six at the door.')
K.quiz('h', 'At Uber, what helped the attacker move inside?', ['A bug', 'Admin credentials stored in a script on a share', 'A new laptop', 'Nothing'], 1, 'Secrets in scripts.', 'Use a vault.')
K.quiz('h', 'The goal of a post incident review is', ['Blame a person', 'Learn and fix so it cannot happen again', 'Hide it', 'Buy tools'], 1, 'Blameless.', 'Crash report style.')
K.quiz('x', 'Interview: what three controls would you push first after reading these six breaches?', ['Firewall, antivirus, VPN', 'Phishing resistant MFA on every remote and admin path, strong help desk verification, and identity detection with session revocation', 'Longer passwords only', 'Nothing'], 1, 'Identity controls.', 'Plus account hygiene.')

K.calc('e', 'Of 6 breaches, 3 would be stopped by MFA on remote access. What fraction?', '0.5', 'Divide.', ['3 / 6.', 'Fraction.', eq('0.5')], check=0.5)
K.calc('e', 'Change Healthcare: entry 12 Feb, ransomware 21 Feb. Days?', '9', 'Subtract.', ['21 - 12.', 'Days.', eq('9')], check=9)
K.calc('m', 'Storm-0558 reached about 25 organisations. The CSRB report came 2 April 2024. Organisations per year if it ran one year?', '25', 'Divide by 1.', ['25 / 1.', 'Per year.', eq('25')], check=25)
K.calc('m', 'MGM estimated about 100 million dollars. If MFA reset checks cost 200000 dollars, how many times bigger was the loss?', '500', 'Divide.', ['100000000 / 200000.', 'Times.', eq('500')], check=500)
K.calc('h', 'Detection on day 2 of 9 leaves how many days of warning?', '7', 'Subtract.', ['9 - 2.', 'Days.', eq('7')], check=7)
K.calc('h', 'About 165 Snowflake customer organisations were notified. If each had 3 service accounts without MFA, how many accounts?', '495', 'Multiply.', ['165 &times; 3.', 'Accounts.', eq('495')], check=495)

K.assign('fix', 'e', 'Map a way in to a fix',
         '<p>Write <code>fix(way_in)</code>. Return "MFA" if way_in contains "no MFA", "passkeys" if it contains "push", "caller checks" if it contains "help desk", else "review".</p>',
         '''
def fix(way_in):
    # your code here
    pass
''', [('fix("portal with no MFA")', 'MFA'), ('fix("MFA push fatigue")', 'passkeys'), ('fix("help desk reset")', 'caller checks'), ('fix("forged token")', 'review')],
         '''
def fix(way_in):
    if "no MFA" in way_in:
        return "MFA"
    if "push" in way_in:
        return "passkeys"
    if "help desk" in way_in:
        return "caller checks"
    return "review"
''', 'Check in order.', '<p>Order matters: "MFA push" contains MFA but not "no MFA".</p>')
K.assign('days', 'm', 'Days inside',
         '<p>Write <code>days_inside(entry, damage)</code>. Both are strings like "2024-02-12". Return the number of days between them.</p>',
         '''
from datetime import date

def days_inside(entry, damage):
    # your code here
    pass
''', [('days_inside("2024-02-12", "2024-02-21")', 9), ('days_inside("2024-01-01", "2024-01-01")', 0), ('days_inside("2024-02-28", "2024-03-01")', 2)],
         '''
from datetime import date

def days_inside(entry, damage):
    return (date.fromisoformat(damage) - date.fromisoformat(entry)).days
''', 'date.fromisoformat.', '<p>2024 is a leap year, so 28 February to 1 March is 2 days.</p>')

K.must('Pattern', 'Almost every big breach started with an identity: old account, push fatigue, help desk reset, forged token, stolen password.')
K.must('Cases', 'Colonial 2021, Uber 2022, MGM 2023, Storm-0558 2023 (CSRB 2 Apr 2024), Change Healthcare 2024, Snowflake customers 2024.')
K.must('Time inside', 'Change Healthcare: 12 to 21 Feb 2024, nine days. Every day is a chance to detect.')
K.must('Top fix', 'Phishing resistant MFA on every remote and admin path. Then help desk checks, account hygiene, vaults, key protection.')
K.must('Reviews', 'Blameless post incident reviews, like air crash reports, shared widely.')

T = K.topic(
    slug='zt-breaches', topic='zt-breaches', step=(1, 'Detect and learn', 'zt-d1', 'Catching identity attacks and learning from real breaches.', 'Detection and careers'),
    title='Lessons from real identity breaches: six cases and the fixes that repeat', short='Breach lessons', badge='1.2', minutes=40,
    lead='Colonial Pipeline, Uber, MGM, Storm-0558, Change Healthcare and Snowflake customers, step by step: how each got in, the days inside, and the small set of fixes that would have stopped them.',
    desc='identity breaches, Colonial Pipeline, Uber 2022, MGM Resorts, Scattered Spider, Storm-0558, CSRB, Change Healthcare, Snowflake, UNC5537, MFA fatigue, help desk, forged tokens, dwell time, post incident review',
    summary='Six identity breaches and the fixes that repeat.',
    keywords=['breaches', 'case studies', 'MFA', 'help desk', 'lessons'],
    recap='<p>Read the crash reports, close the same doors, and watch the days in between.</p>',
    added='2026-12-08')
