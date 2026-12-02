# SOC 2.3: ransomware readiness. Checked against the joint CISA and partners #StopRansomware Guide (updated October
# 2023), NIST IR 8374 (Ransomware Risk Management, a CSF profile), the 3-2-1 backup rule and its common 3-2-1-1-0
# extension, MITRE ATT&CK T1486 Data Encrypted for Impact, T1490 Inhibit System Recovery, T1567 Exfiltration Over Web
# Service and T1133 External Remote Services, the US Treasury OFAC advisory on ransomware payments (September 2021),
# the No More Ransom project (Europol, Dutch police and industry partners, since 2016), reporting on Colonial Pipeline
# (May 2021, a VPN account without MFA, 75 bitcoin paid, 63.7 bitcoin later seized by the US Department of Justice),
# Maersk and NotPetya (June 2017, rebuilt with the help of one domain controller in Ghana that was offline during a
# power cut), and the ransomware attack on AIIMS New Delhi in November 2022.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-ransom')
K = Kit()

K.code('backup321', r'''
# Check backup plans against the 3-2-1-1-0 rule (made up organisations)
plans = {"small shop": {"copies": 2, "media": 1, "offsite": 0, "offline": 0, "tested": False},
         "school":     {"copies": 3, "media": 2, "offsite": 1, "offline": 0, "tested": False},
         "clinic":     {"copies": 3, "media": 2, "offsite": 1, "offline": 1, "tested": True}}
for name, p in plans.items():
    gaps = []
    if p["copies"] < 3: gaps.append("3 copies")
    if p["media"] < 2: gaps.append("2 kinds of storage")
    if p["offsite"] < 1: gaps.append("1 copy off site")
    if p["offline"] < 1: gaps.append("1 offline or immutable copy")
    if not p["tested"]: gaps.append("a test restore with 0 errors")
    print(f"{name:11}", "meets 3-2-1-1-0" if not gaps else "still needs " + ", ".join(gaps))
''')

K.code('rpo', r'''
# How much data could we lose (RPO), and how long would a restore take (RTO)? (made up systems)
SPEED = 0.25          # terabytes restored per hour
systems = [("payroll DB", 24, 4, 0.5, 8), ("file share", 24, 24, 8, 24), ("web shop", 1, 1, 0.2, 2)]
# name, backup every (h), RPO target (h), size (TB), RTO target (h)
for name, every, rpo, size, rto in systems:
    restore = size / SPEED
    a = "ok " if every <= rpo else "FIX"
    b = "ok" if restore <= rto else "FIX"
    print(f"{name:10} lose up to {every:2} h (target {rpo:2}) {a}   restore {restore:4.1f} h (target {rto:2}) {b}")
''')

K.code('renames', r'''
# Ransomware renames and rewrites files very fast. Count renames per minute on one server (made up numbers)
LIMIT = 100
per_minute = [(0, 3), (1, 2), (2, 4), (3, 180), (4, 950)]
decoy_touched_at = 3                    # a decoy file nobody should open, such as ~budget-2026.xlsx
for minute, n in per_minute:
    flags = []
    if n > LIMIT: flags.append("mass renames")
    if minute == decoy_touched_at: flags.append("decoy file changed")
    print(f"minute {minute}: {n:4} renames", "ALERT: " + " and ".join(flags) + ", isolate FILES-01" if flags else "")
''')

K.code('order', r'''
# Restore services in the right order: each one only after the things it needs (made up dependencies)
needs = {"web shop": ["SQL", "DNS"], "SQL": ["AD", "DNS"], "email": ["AD", "DNS"],
         "AD": [], "payroll app": ["SQL"], "DNS": ["AD"]}
done = []
while len(done) < len(needs):
    for service, deps in needs.items():
        if service not in done and all(d in done for d in deps):
            done.append(service)
            print(f"{len(done)}. restore {service}" + (f" (needs {', '.join(deps)})" if deps else " (needs nothing)"))
''')

K.code('entropy', r'''
# Encrypted data looks random. Shannon entropy measures that, in bits per byte (0 to 8)
import math, random
from collections import Counter

def entropy(data):
    n = len(data)
    return -sum(c / n * math.log2(c / n) for c in Counter(data).values())

text = b"Quarterly report: sales grew in every region. " * 4
random.seed(7)
scrambled = random.randbytes(len(text))        # stands in for an encrypted file (short, so below 8, big files get close to 8)
print(f"normal text:    {entropy(text):.2f} bits per byte")
print(f"encrypted-like: {entropy(scrambled):.2f} bits per byte")
print("Many files suddenly jumping to high entropy is a strong ransomware signal.")
''')

PLAN = '''Ransomware readiness checklist (review every quarter)
Prevent
  [ ] MFA on VPN, remote access, email and every admin account
  [ ] Internet facing systems patched, KEV list items within days
  [ ] Admin accounts separate from daily accounts (tier model)
Detect
  [ ] EDR on every server and laptop, alerts watched day and night
  [ ] Decoy files on file shares, alert on any change
  [ ] Alerts for shadow copy deletion and backup job changes
Recover
  [ ] 3-2-1-1-0 backups, one copy offline or immutable
  [ ] Backup console on separate accounts with MFA
  [ ] Restore test this quarter: ____ servers, ____ hours, 0 errors
  [ ] Restore order agreed: AD, DNS, databases, then apps
Respond
  [ ] Printed playbook and phone list, backup chat channel
  [ ] Insurer, legal, and law enforcement contacts ready'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why ransomware readiness is planned in calm times', f'''
{talk('Ransomware is software that locks an organisation’s files by encrypting them, and criminals then demand money for the key. Most groups now also steal a copy of the data first and threaten to publish it, which is called double extortion. In May 2021, Colonial Pipeline, which carries a large share of the fuel on the US east coast, shut its pipeline for several days after attackers got in through a VPN account that had no MFA. The company paid 75 bitcoin, and the US Department of Justice later seized back 63.7 of them. In November 2022, AIIMS, one of India’s largest hospitals, had its servers hit and ran many services by hand for days. And when NotPetya destroyed Maersk’s systems in June 2017, the company rebuilt its network from one domain controller in Ghana that survived only because a power cut had kept it offline. The lesson in all three: prevention lowers the chance, early detection limits the spread, and offline backups decide whether you can recover on your own.')}
{risk('Without readiness, ransomware can stop an entire organisation for weeks, destroy backups, leak stolen data and push leaders toward paying criminals with no guarantee of getting data back.')}
{wwh('Ransomware readiness is the set of preventions, detections, backups and plans that let an organisation survive a ransomware attack and recover without paying.',
     'Ransomware is one of the most damaging and common attacks, and recovery depends almost entirely on what was prepared before.',
     'Close the common entry points with MFA and patching, detect mass encryption early, keep offline or immutable backups, test restores, and rehearse the response.')}
{viz('ehransom')}
''', kw=['ransomware', 'double extortion', 'Colonial Pipeline', 'AIIMS', 'Maersk', 'NotPetya', 'offline backups', 'readiness', '#StopRansomware'])

K.lesson('how', 'How a ransomware attack unfolds, and where to stop it', f'''
{talk('Ransomware rarely starts with encryption. Intruders first get in, often through a remote access service without MFA, an unpatched internet facing system or a phishing email. They spend days or weeks gaining admin rights, finding backups and copying data out. Encryption is the last, loud step. Every stage before it is a chance to stop them, which is why defenders map their controls to each stage rather than only watching for the final step.')}
{table(['Stage', 'What happens (in plain words)', 'Defences that help most'], [
    ['Getting in', 'Stolen passwords on VPN or remote desktop, unpatched servers, phishing', 'MFA everywhere, patching the KEV list fast, phishing defences'],
    ['Gaining control', 'Moving to more machines and getting admin rights', 'Tier model, LAPS, EDR, alerts on new admins'],
    ['Finding backups', 'Looking for backup servers and consoles', 'Separate backup accounts with MFA, immutable storage'],
    ['Stealing data', 'Copying files out to cloud storage', 'Egress monitoring, DLP, alerts on large uploads'],
    ['Encrypting', 'Deleting shadow copies, then encrypting files', 'Decoy files, mass rename alerts, automatic isolation']])}
{attck([['T1133', 'External remote services', 'MFA on VPN and remote access, close unused services'],
        ['T1567', 'Exfiltration over web service', 'Alert on large uploads to new cloud storage sites'],
        ['T1490', 'Inhibit system recovery', 'Alert on shadow copy deletion and backup changes'],
        ['T1486', 'Data encrypted for impact', 'Mass rename and entropy alerts, decoy files, isolation']])}
''', kw=['attack stages', 'initial access', 'privilege escalation', 'exfiltration', 'encryption', 'T1133', 'T1567', 'T1490', 'T1486', 'KEV', 'MFA'])

K.lesson('backups', 'Backups that survive: 3-2-1-1-0, RPO and RTO', f'''
{talk('Backups are the heart of recovery, but only if the attacker cannot reach them. The classic 3-2-1 rule says keep 3 copies of data, on 2 different kinds of storage, with 1 copy off site. Many teams now add 1 copy that is offline or immutable, meaning it cannot be changed or deleted for a set time even by an admin, and 0 errors when a test restore is checked. Two numbers guide the plan. The recovery point objective, RPO, is how much data you can afford to lose, which depends on how often you back up. The recovery time objective, RTO, is how long you can afford to be down, which depends on how fast you can restore.')}
{run('backup321')}
{run('rpo')}
{note('A backup that has never been restored is a hope, not a backup. Test restores every quarter, and time them, so your RTO is a measured number.', 'warn')}
''', kw=['3-2-1', '3-2-1-1-0', 'immutable backups', 'offline backups', 'air gap', 'RPO', 'RTO', 'restore test', 'backup console', 'separate credentials'])

K.lesson('detect', 'Detecting ransomware before it finishes', f'''
{talk('Encryption is noisy. Files are renamed and rewritten very fast, often with a new extension, and their content suddenly looks random. Shadow copies and backup jobs are deleted or changed just before. Defenders watch for these signs with EDR rules, decoy files that no real person ever opens, and alerts on shadow copy deletion. The best tools isolate the affected machines automatically within seconds, because every minute saves more servers.')}
{run('renames')}
{run('entropy')}
''', kw=['detection', 'mass renames', 'entropy', 'decoy files', 'canary files', 'shadow copies', 'EDR', 'automatic isolation'])

K.lesson('recover', 'Recovering: the restore order and the question of paying', f'''
{talk('Recovery follows a plan. First make sure the intruder is fully removed, or they will simply encrypt the restored systems again. Then restore in dependency order: identity such as Active Directory first, then DNS, then databases, then the applications that use them. Reset privileged passwords, including the krbtgt account twice if the domain was touched. On paying: law enforcement agencies including the FBI advise against it, payment does not guarantee working keys or deletion of stolen data, and paying certain sanctioned groups can break the law, as the US Treasury warned in 2021. Before anything else, check the free No More Ransom project, which offers decryption tools for many older ransomware families.')}
{run('order')}
{deep('Rebuilding identity first', '<p>Maersk’s 2017 recovery depended on one surviving domain controller. Today many teams keep an offline copy of Active Directory, or a documented forest recovery plan, so identity can be rebuilt first. Without it, nothing else can sign in.</p>')}
''', kw=['recovery', 'restore order', 'dependencies', 'Active Directory first', 'krbtgt', 'paying ransom', 'OFAC', 'No More Ransom', 'decryptors', 'forest recovery'])

K.lesson('plan', 'A readiness checklist you can use', f'''
{talk('Readiness is a short list done well, and checked often. CISA’s #StopRansomware Guide and NIST IR 8374 give longer lists, but most of the benefit comes from a few items: MFA on every remote and admin login, fast patching of internet facing systems, separated admin accounts, EDR with alerts watched around the clock, offline or immutable backups with tested restores, and a printed plan.')}
{show('A quarterly readiness checklist', PLAN, {2: 'Missing MFA on remote access was the entry point at Colonial Pipeline.', 9: 'Shadow copy deletion is one of the loudest early warnings.', 11: 'The intruder should not be able to sign in to the backup console with stolen domain admin rights.', 13: 'Restore identity first, or nothing else can sign in.'}, 'text')}
''', kw=['readiness checklist', 'CISA', '#StopRansomware Guide', 'NIST IR 8374', 'MFA', 'patching', 'EDR', 'quarterly review'])

K.lesson('setup', 'Setting it up: practise backup and restore at home', f'''
{setup('A safe ransomware readiness lab', [
    ['Lab machines', 'Two virtual machines in VirtualBox or Hyper-V on a host only network, never your real files.'],
    ['Backups', 'Use restic or Windows File History to back up a folder of sample files to a second virtual disk.'],
    ['Immutable copy', 'Try object lock in a free MinIO server in your lab, so a backup cannot be deleted for 7 days.'],
    ['Restore drill', 'Delete the sample folder, restore it, and time how long it takes. Record the result.'],
    ['Detection', 'Install Sysmon or osquery and watch file events while you rename 50 sample files with a script.'],
    ['Never', 'Do not download real ransomware samples. Rename and copy harmless files to practise detection.']])}
{lab('Write a one page readiness report for a made up 50 person company: which 3-2-1-1-0 items it has, its RPO and RTO for three systems, the restore order, and three fixes for next quarter.')}
''', kw=['setup', 'lab', 'restic', 'File History', 'MinIO', 'object lock', 'restore drill', 'Sysmon', 'osquery'])

K.lesson('teams', 'Red, Blue and Purple against ransomware', f'''
{teams('With written permission, tests the paths ransomware groups use to get in and gain admin rights, and checks whether backups can be reached from a normal admin account, without running any harmful software.',
       'Hardens remote access, watches EDR and decoy alerts, keeps and tests backups, and leads the recovery.',
       'Runs agreed, harmless simulations such as mass renames of test files, and measures how fast alerts fire and isolation happens.')}
{detect('Early warnings of a ransomware attack', [
    ['VPN sign in without MFA from a new country', 'VPN and identity logs', 'Block, reset, enforce MFA'],
    ['New domain admin added', 'Directory audit log', 'Confirm with a change ticket, remove if unknown'],
    ['Shadow copies deleted', 'EDR, Windows event logs', 'Isolate the device at once'],
    ['Large upload to unknown cloud storage', 'Proxy or firewall logs', 'Block, investigate the account'],
    ['Decoy file changed or mass renames', 'File server audit, EDR', 'Isolate server, start the playbook']])}
''', kw=['red team', 'blue team', 'purple team', 'simulation', 'early warnings'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner keeps backups of their own files and knows not to open strange attachments. A student explains 3-2-1-1-0, RPO and RTO and runs a restore drill. A professional builds backup and detection controls for a company and runs ransomware tabletop exercises. An expert leads recovery of whole organisations, rebuilds identity systems and advises leaders on hard decisions under pressure.')}
{ladder(
    '<p>Back up your own files, keep one copy disconnected, report strange messages.</p>',
    '<p>3-2-1-1-0, RPO and RTO, attack stages, detection signals, restore order.</p>',
    '<p>Immutable backups, isolated backup consoles, EDR rules, tabletop exercises, tested recovery plans.</p>',
    '<p>Enterprise recovery leadership, identity forest recovery, crisis decisions, insurer and law enforcement liaison.</p>')}
{grow('Explain the 3-2-1-1-0 rule.', 'Run a timed restore drill.', 'Lead a ransomware recovery programme.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: ransomware can stop a whole organisation. Colonial Pipeline 2021, AIIMS 2022, Maersk 2017. Double extortion steals data too.',
    '<b>Stages</b>: get in, gain control, find backups, steal data, encrypt. Stop it early. T1133, T1567, T1490, T1486.',
    '<b>Backups</b>: 3-2-1-1-0, one offline or immutable copy, separate backup accounts, RPO and RTO, tested restores.',
    '<b>Detect</b>: mass renames, high entropy, decoy files, shadow copy deletion, automatic isolation.',
    '<b>Recover</b>: remove the intruder first, restore identity then DNS then data then apps. Avoid paying, check No More Ransom.',
    '<b>Plan</b>: a short quarterly checklist based on the #StopRansomware Guide and NIST IR 8374.'],
    'Section 6: cloud, container and device defence.')}
{files('Two tasks: a 3-2-1-1-0 checker and a restore order planner.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does ransomware do?', ['Speeds up computers', 'Encrypts files and demands money for the key', 'Backs up data', 'Blocks spam'], 1, 'Locks files.', 'Many groups also steal data first.')
K.quiz('e', 'What is double extortion?', ['Asking twice', 'Encrypting data and also threatening to publish a stolen copy', 'Two ransom notes', 'Two attackers'], 1, 'Encrypt plus leak.', 'Backups alone do not solve the leak.')
K.quiz('e', 'In 3-2-1, how many copies should be off site?', ['0', '1', '2', '3'], 1, 'One.', 'Plus one offline or immutable in 3-2-1-1-0.')
K.quiz('e', 'What is an immutable backup?', ['A slow backup', 'A copy that cannot be changed or deleted for a set time', 'A printed copy', 'A copy on the same server'], 1, 'Locked.', 'Even stolen admin rights cannot delete it.')
K.quiz('m', 'What is RPO?', ['How long you can be down', 'How much data you can afford to lose', 'A type of malware', 'A firewall'], 1, 'Data loss.', 'Set by backup frequency.')
K.quiz('m', 'What is RTO?', ['How long you can afford to be down', 'How much data you lose', 'A backup format', 'A log'], 0, 'Downtime.', 'Measure it with restore drills.')
K.quiz('m', 'How did attackers get into Colonial Pipeline in 2021?', ['A USB stick', 'A VPN account without MFA', 'A QR code', 'A printer'], 1, 'No MFA.', 'MFA on remote access is a top control.')
K.quiz('m', 'Why is deleting shadow copies a warning sign?', ['It saves space', 'Ransomware often removes them so files cannot be restored', 'It is a normal update', 'It speeds up the disk'], 1, 'T1490.', 'Alert and isolate at once.')
K.quiz('m', 'Why does encrypted data have high entropy?', ['It is bigger', 'It looks random, using all byte values evenly', 'It is compressed text', 'It has more words'], 1, 'Randomness.', 'Close to 8 bits per byte for large files.')
K.quiz('h', 'What should be restored first after a domain wide attack?', ['The web shop', 'Identity, such as Active Directory', 'Printers', 'Email newsletters'], 1, 'Identity.', 'Nothing else can sign in without it.')
K.quiz('h', 'What saved Maersk’s recovery after NotPetya?', ['Paying the ransom', 'One domain controller in Ghana that was offline during a power cut', 'A cloud backup', 'A decryptor'], 1, 'Offline by luck.', 'Plan for it instead of relying on luck.')
K.quiz('h', 'Why should the backup console use separate accounts with MFA?', ['It is cheaper', 'So stolen domain admin rights cannot reach and delete backups', 'For speed', 'Law requires it'], 1, 'Separation.', 'Attackers hunt for backups before encrypting.')
K.quiz('x', 'Why can paying a ransom create legal risk in the US?', ['It is always legal', 'Paying sanctioned groups can break sanctions rules, as OFAC warned in 2021', 'Banks forbid bitcoin', 'Insurance bans it'], 1, 'Sanctions.', 'Legal must be involved in any payment discussion.')
K.quiz('x', 'What does the No More Ransom project offer?', ['Insurance', 'Free decryption tools for many ransomware families', 'Backups', 'Lawyers'], 1, 'Free decryptors.', 'Check it before anything else.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'In the 3-2-1 rule, how many copies of the data should exist in total?', '3', 'The first number.', ['3 copies.', '2 kinds of storage, 1 off site.', eq('3')], check=3)
K.calc('e', 'Backups run every 24 hours. Ransomware hits 23 hours after the last one. How many hours of changes are lost?', '23', 'Time since the last backup.', ['Last backup: 23 hours ago.', 'Everything after it is lost.', eq('23 hours')], check=23)
K.calc('e', 'Eight servers. Isolation happened after 2 were encrypted. How many were saved?', '6', '8 &minus; 2.', ['Total: 8.', 'Encrypted: 2.', eq('6 saved')], check=6)
K.calc('m', 'Restoring 6 TB at 0.25 TB per hour takes how many hours?', '24', '6 / 0.25.', ['6 / 0.25.', '= 24.', eq('24 hours')], check=24)
K.calc('m', '900 files are renamed in one minute. How many per second?', '15', '900 / 60.', ['One minute = 60 seconds.', '900 / 60.', eq('15 per second')], check=15)
K.calc('m', 'The RPO target is 4 hours. At least how many backups per day are needed?', '6', '24 / 4.', ['A day has 24 hours.', '24 / 4.', eq('6 backups')], check=6)
K.calc('h', 'Colonial Pipeline paid 75 bitcoin and 63.7 were seized back. What percent was recovered, to one decimal place?', '84.9', '63.7 / 75 &times; 100.', ['63.7 / 75 &asymp; 0.8493.', '&times; 100, round.', eq('84.9%')], check=84.9)
K.calc('h', 'Downtime costs 20,000 per hour. Readiness cut recovery from 5 days to 1 day. How much was saved?', '1920000', '(120 &minus; 24) &times; 20,000.', ['5 days = 120 h, 1 day = 24 h.', 'Saved 96 h &times; 20,000.', eq('1,920,000')], check=1920000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rule32110', 'e', 'A 3-2-1-1-0 checker',
         '<p>Write <code>missing(copies, media, offsite, offline, errors)</code> that returns a list of the rules not met, using these labels in this order: <code>"3 copies"</code>, <code>"2 media"</code>, <code>"1 offsite"</code>, <code>"1 offline"</code>, <code>"0 errors"</code>.</p>',
         '''
def missing(copies, media, offsite, offline, errors):
    # your code here
    pass
''', [('missing(3, 2, 1, 1, 0)', []), ('missing(2, 1, 0, 0, 3)', ['3 copies', '2 media', '1 offsite', '1 offline', '0 errors']), ('missing(3, 2, 1, 0, 0)', ['1 offline'])],
         '''
def missing(copies, media, offsite, offline, errors):
    out = []
    if copies < 3: out.append("3 copies")
    if media < 2: out.append("2 media")
    if offsite < 1: out.append("1 offsite")
    if offline < 1: out.append("1 offline")
    if errors != 0: out.append("0 errors")
    return out
''', 'One if statement per rule, in order.', '<p>A quick check like this belongs in every quarterly review.</p>')
K.assign('restoreorder', 'm', 'A restore order planner',
         '<p>Write <code>plan(needs)</code>, where needs maps each service to the list of services it depends on. Return a list in which every service comes after everything it needs. When several are ready at once, take them in alphabetical order. Return <code>None</code> if the dependencies form a loop.</p>',
         '''
def plan(needs):
    # your code here
    pass
''', [('plan({"app": ["db"], "db": ["ad"], "ad": []})', ['ad', 'db', 'app']), ('plan({"b": [], "a": []})', ['a', 'b']), ('plan({"x": ["y"], "y": ["x"]})', None)],
         '''
def plan(needs):
    done = []
    while len(done) < len(needs):
        ready = sorted(s for s, d in needs.items() if s not in done and all(x in done for x in d))
        if not ready:
            return None
        done.append(ready[0])
    return done
''', 'Repeatedly pick the alphabetically first service whose needs are all done. If none is ready, there is a loop.', '<p>This is a topological sort, and it is exactly how recovery plans are ordered.</p>')

K.must('Why', 'Ransomware encrypts and often steals data (double extortion). Colonial Pipeline 2021, AIIMS 2022, Maersk 2017.')
K.must('Stages', 'Get in, gain control, find backups, steal data, encrypt. Stop it early with MFA, patching, tiering. T1133, T1567, T1490, T1486.')
K.must('Backups', '3-2-1-1-0 with an offline or immutable copy, separate backup accounts with MFA, RPO and RTO, quarterly restore tests.')
K.must('Detect', 'Mass renames, high entropy, decoy files, shadow copy deletion, automatic isolation by EDR.')
K.must('Recover', 'Remove the intruder first, restore identity then DNS then data then apps, reset privileged passwords. Avoid paying, check No More Ransom, involve legal.')

T = K.topic(
    slug='eh-ransom', topic='eh-ransom', step=(2, 'Responding', 'eh-s2', 'Handling incidents from first alert to lessons learned: response playbooks, phishing and ransomware.', 'Security operations'),
    title='Ransomware readiness: prevention, backups, early detection and recovery', short='Ransomware readiness', badge='2.3', minutes=80,
    lead='How defenders prepare for ransomware: the stages of an attack and where to stop it, 3-2-1-1-0 backups with RPO and RTO, detecting mass encryption early, recovering in the right order, and a quarterly readiness checklist.',
    desc='ransomware, double extortion, Colonial Pipeline, AIIMS, Maersk NotPetya, 3-2-1-1-0, immutable backups, RPO, RTO, mass renames, entropy, decoy files, shadow copies, T1486, T1490, restore order, No More Ransom, OFAC, #StopRansomware, NIST IR 8374',
    summary='Why readiness matters, attack stages, backups, detection, recovery and paying, a readiness checklist, a home lab and team roles.',
    keywords=['ransomware', 'backups', '3-2-1', 'RPO', 'RTO', 'recovery'],
    recap='<p>Use MFA and patch fast, separate admin and backup accounts, keep offline or immutable backups and test them, detect mass encryption early, and restore identity first.</p>',
    added='2026-12-02')
