# SOC 1.4: deception, honeypots and honeytokens. Checked against Clifford Stoll's account in The Cuckoo's Egg (1989)
# of tracing an intruder at Lawrence Berkeley Laboratory in 1986 after a 75 cent accounting difference, using decoy
# files to keep the intruder connected, the Honeynet Project (founded 1999), MITRE Engage (2022, the successor to
# MITRE Shield), Thinkst's free Canarytokens service and the open source OpenCanary, the Cowrie SSH and Telnet
# honeypot, Deutsche Telekom Security's T-Pot platform, Microsoft guidance on honey accounts and Defender for
# Identity honeytoken tags, and ATT&CK entries T1021, T1552, T1087 and T1018.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-deception')
K = Kit()

K.code('odds', r'''
# If an intruder looks at m of N hosts at random and d of them are decoys, what is the chance they touch at least one?
from math import comb

N = 200                      # hosts on the network, decoys included
for d in (0, 2, 5, 10):
    row = []
    for m in (5, 20, 50):
        p_miss = comb(N - d, m) / comb(N, m)       # every visited host is a real one
        row.append(f"m={m:2}: {1 - p_miss:6.1%}")
    print(f"{d:2} decoys  ", "   ".join(row))
''')

K.code('tokens', r'''
# Honeytokens: give every placement its own unique fake secret, so an alert also says WHERE it was found (made up)
import hashlib

places = ["finance share /Q4/passwords.xlsx", "laptop PC-12 browser bookmarks", "old wiki page 'server list'",
          "git repo infra-scripts config.yml"]
tokens = {}
for p in places:
    tok = "AKIAFAKE" + hashlib.sha256(p.encode()).hexdigest()[:12].upper()      # looks like a cloud key, works nowhere
    tokens[tok] = p
    print(f"{tok}  placed in: {p}")

seen_in_cloud_log = "AKIAFAKE" + hashlib.sha256(b"git repo infra-scripts config.yml").hexdigest()[:12].upper()
print("\nALERT: someone tried", seen_in_cloud_log)
print("It was planted in:", tokens[seen_in_cloud_log], "-> that repository has leaked or been read by an intruder")
''')

K.code('honey_account', r'''
# A honey account in Active Directory: attractive name, never used, so any event about it is an alert (made up events)
HONEY = {"svc_sql_admin_old"}
events = [("4624", "asha", "PC-12"), ("4768", "svc_sql_admin_old", "PC-31"), ("4625", "ravi", "PC-07"),
          ("4769", "svc_sql_admin_old", "PC-31"), ("4624", "it_meena", "SRV07")]
NAMES = {"4624": "sign in", "4625": "failed sign in", "4768": "Kerberos ticket requested", "4769": "service ticket requested"}
for eid, acct, host in events:
    if acct in HONEY:
        print(f"ALERT {eid} {NAMES[eid]} for honey account {acct} from {host} -> investigate {host} now")
print("Normal work never touches this account, so false alarms are very rare.")
''')

K.code('honeypot_log', r'''
# What an internet facing SSH honeypot records (made up Cowrie style events, documentation addresses)
import json
from collections import Counter

lines = [
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "root"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "admin"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "198.51.100.9", "username": "pi"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "192.0.2.15", "username": "root"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "ubuntu"}',
]
events = [json.loads(l) for l in lines]
users = Counter(e["username"] for e in events)
ips = Counter(e["src_ip"] for e in events)
print("usernames tried:", users.most_common())
print("busiest sources:", ips.most_common(2))
print("Lesson for your real servers: no root sign in, no default accounts such as pi, keys only.")
''')

K.code('precision', r'''
# Why decoy alerts are so valuable: compare their precision with a normal behaviour rule (worked example)
rules = {"behaviour rule: odd admin tool use": (400, 6), "decoy file server touched": (3, 3), "honey account used": (2, 2)}
for name, (alerts, real) in rules.items():
    print(f"{name:38} alerts {alerts:3}, real {real}, precision {real / alerts:.0%}")
print("Decoys do not replace rules, but almost every decoy alert deserves immediate attention.")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why set traps for intruders', f'''
{talk('Most detection looks for bad activity hidden among millions of good events, which is why false alarms are common. Deception turns this around. Defenders place things that no honest person or program ever needs to touch: a decoy server, a fake file, a fake password or key, an account that nobody uses. Then any touch at all is suspicious. The idea is old. In 1986 Clifford Stoll, an astronomer looking after computers at Lawrence Berkeley Laboratory, followed up a 75 cent difference in the computer accounts and found an intruder. To keep the intruder connected long enough to trace the call, he created a set of convincing fake files about a made up project. The intruder took the bait, and the trace led to a group in Germany. Stoll told the story in the book The Cuckoo’s Egg. Today the same ideas are cheap and easy: decoy hosts, honeytokens and honey accounts.')}
{risk('Without deception, an intruder who moves quietly using normal tools can explore for days. Decoys give defenders a high confidence alarm early in that exploration, before real data is reached.')}
{wwh('Deception means placing decoys, such as fake servers, files, credentials and accounts, that raise an alert when touched.',
     'Honest users never touch them, so alerts are almost never false, and intruders exploring a network often trip them early.',
     'Place a few realistic decoys and honeytokens where an intruder would look, connect them to the SIEM, keep them believable, and practise the response.')}
{viz('ehdecoy')}
''', kw=['deception', 'decoys', 'honeypot', 'honeytoken', 'honey account', 'Clifford Stoll', 'The Cuckoo’s Egg', 'Lawrence Berkeley Laboratory', 'high confidence alerts'])

K.lesson('kinds', 'Kinds of deception', f'''
{talk('Deception comes in many sizes. A honeypot is a whole decoy system, such as a fake server. Low interaction honeypots only pretend to offer a service and record connection attempts. High interaction honeypots are real systems that let an intruder do more, which teaches more but needs careful isolation. Honeytokens are small bait items: a fake API key, a fake document that calls home when opened, a fake database row, or a fake entry in a password file. Honey accounts are directory accounts that nobody uses. Honeynets are whole decoy networks, the focus of the Honeynet Project since 1999.')}
{table(['Kind', 'Example', 'Effort', 'What an alert means'], [
    ['Low interaction honeypot', 'OpenCanary pretending to be a file server', 'Low', 'Something on the network is exploring'],
    ['High interaction honeypot', 'A real, isolated server watched closely', 'High', 'Detailed view of an intruder’s actions'],
    ['Honeytoken: fake cloud key', 'A key in a config file that works nowhere', 'Very low', 'That file was read by someone it should not have been'],
    ['Honeytoken: document', 'A Word file that contacts a server when opened', 'Very low', 'Someone opened a file they had no reason to'],
    ['Honey account', 'An AD account with an attractive name, never used', 'Low', 'Someone is using or testing stolen or listed credentials'],
    ['Internet honeypot', 'Cowrie on a public address', 'Medium', 'Who scans the internet, and what they try']])}
''', kw=['honeypot', 'low interaction', 'high interaction', 'honeytoken', 'canary token', 'honey account', 'honeynet', 'Honeynet Project', 'OpenCanary', 'Cowrie'])

K.lesson('place', 'Where to place decoys', f'''
{talk('A decoy only works if an intruder finds it before they find what they want. Think about how someone exploring your network would look around: lists of servers, shared folders, saved passwords, scripts and config files, cloud keys, admin accounts. Put decoys in those places, and make them look real, with believable names, sizes and dates. Even a handful helps a lot. The program below shows the chance that someone visiting a few hosts at random touches at least one decoy.')}
{run('odds')}
{eq('P(touch at least one decoy) = 1 &minus; C(N &minus; d, m) / C(N, m)')}
{run('tokens')}
{steps('Placing a decoy well', ['Pick a spot an intruder would explore, such as a server list, a share or a script.',
       'Make the decoy believable: realistic name, contents and age.',
       'Give each placement a unique token, so an alert also tells you where it was found.',
       'Connect the alert to the SIEM with a high priority.',
       'Tell only the people who need to know, and record every decoy in a private register.'])}
''', kw=['decoy placement', 'believability', 'unique tokens', 'probability', 'combinations', 'lateral movement', 'discovery', 'decoy register'])

K.lesson('accounts', 'Honey accounts and credentials in Active Directory', f'''
{talk('Honey accounts are one of the easiest and strongest decoys inside a Windows domain. Create an account with an attractive name, such as an old SQL admin, give it a long random password, never use it, and alert on any sign in attempt or Kerberos ticket request for it. Microsoft Defender for Identity can tag accounts as honeytokens and alert on their use automatically. You can also leave fake saved credentials or scripts that mention the account in places an intruder might search. Make sure the account has no real rights, so even if someone did manage to use it, nothing could be done with it.')}
{run('honey_account')}
''', kw=['honey account', 'Active Directory', 'event 4768', 'event 4769', 'event 4625', 'Defender for Identity honeytoken', 'fake credentials', 'no rights'])

K.lesson('internet', 'Internet facing honeypots and what they teach', f'''
{talk('A honeypot on a public address shows what the internet throws at every server: constant scans, guesses at common usernames and passwords, and attempts to use known flaws. Cowrie is a popular SSH and Telnet honeypot, and T-Pot from Deutsche Telekom Security bundles many honeypots with dashboards. The lessons are practical. If honeypots see thousands of guesses for root, admin and pi every day, your real servers must not allow those accounts to sign in with passwords. Run internet honeypots only on separate, isolated machines or cloud accounts, never on your company network, and check your provider’s rules first.')}
{run('honeypot_log')}
{note('A honeypot must never be used to attack back, and data it records may include personal data about the people connecting. Ask your legal or privacy team before running one, and keep it isolated from everything else.', 'warn')}
''', kw=['internet honeypot', 'Cowrie', 'T-Pot', 'SSH honeypot', 'scanning', 'default accounts', 'isolation', 'no hack back', 'privacy', 'legal'])

K.lesson('engage', 'MITRE Engage and planning deception', f'''
{talk('MITRE Engage, released in 2022 as the successor to MITRE Shield, is a free framework for planning adversary engagement, which covers denial, meaning stopping intruders, and deception, meaning showing them false information. It helps you decide what you want to learn or achieve, which activities fit, and how to measure them. For most organisations, the goal is simple: early, reliable detection. More advanced teams use high interaction environments to study intruders’ methods safely, which needs legal advice, isolation and strict rules.')}
{run('precision')}
{versus('Detection rules and decoys', ['', 'Behaviour rules', 'Decoys'], [
    ['False alarms', 'Some, needs tuning', 'Almost none'],
    ['What they cover', 'Many kinds of activity', 'Only what touches the decoy'],
    ['Effort', 'Ongoing writing and tuning', 'Small setup, occasional refresh'],
    ['Best use', 'Broad coverage', 'High confidence early warning']],
    'Use both. Decoys are a cheap, reliable extra layer.')}
''', kw=['MITRE Engage', 'MITRE Shield', 'adversary engagement', 'denial', 'deception planning', 'precision', 'early warning'])

K.lesson('detect', 'Deception signals', f'''
{detect('Decoy alerts', [
    ['Connection to a decoy server', 'OpenCanary or a commercial decoy, SIEM', 'Find the source host and isolate it'],
    ['Honeytoken key used', 'Cloud audit logs, Canarytokens alert', 'Find where that token was placed and how it leaked'],
    ['Decoy document opened', 'Canarytokens alert', 'Check who had access to that folder'],
    ['Honey account sign in or ticket request', 'Domain controllers, Defender for Identity', 'Investigate the source host'],
    ['Decoy database row read', 'Database audit logs', 'Check the application or user that read it']])}
{attck([
    ['Remote services (T1021)', 'Detect: connections to decoy hosts.'],
    ['Unsecured credentials (T1552)', 'Detect: use of planted fake credentials and keys.'],
    ['Account discovery (T1087)', 'Detect: honey accounts queried or used.'],
    ['Remote system discovery (T1018)', 'Detect: decoys scanned or listed.']])}
''', kw=['decoy alerts', 'Canarytokens', 'T1021', 'T1552', 'T1087', 'T1018'])

K.lesson('setup', 'Setting it up: decoys in your lab', f'''
{setup('Free deception in a home lab', [
    ['A honeytoken in minutes', 'Visit canarytokens.org, choose a token type such as a Word document or a fake AWS key, enter your email address for alerts, and place the token in a lab folder.'],
    ['OpenCanary', 'On a lab Linux machine: <code>pip install opencanary</code>, then <code>opencanary --copyconfig</code> to create <code>/etc/opencanaryd/opencanary.conf</code>. Turn on a few services such as SMB or HTTP, and start it with <code>opencanaryd --start</code>.'],
    ['Send alerts to your SIEM', 'Configure OpenCanary’s logger to write JSON to a file that your Wazuh or Elastic agent reads.'],
    ['Honey account', 'In your lab domain from Identity 2.1: <code>New-ADUser -Name svc_sql_admin_old -AccountPassword (Read-Host -AsSecureString) -Enabled $true</code>, then a SIEM rule for any event that names it.'],
    ['Record your decoys', 'Keep a private list of every decoy, where it is and who knows about it.']])}
{lab('In your lab, start OpenCanary on one machine, then from another lab machine connect to it with a browser or a file share. Find the alert in your SIEM and note how long it took to appear. Then open your Canarytokens document and check the email alert.')}
''', kw=['setup', 'canarytokens.org', 'OpenCanary', 'opencanaryd', 'opencanary.conf', 'New-ADUser', 'honey account', 'SIEM integration', 'lab'])

K.lesson('teams', 'Red, Blue and Purple with deception', f'''
{teams('With written permission and without being told where decoys are, explores the test network as an intruder would, so defenders learn which decoys get touched first.',
       'Places, maintains and refreshes decoys, keeps the register private, and responds to every decoy alert at once.',
       'Reviews which decoys were found, which were ignored, and how fast the response was, then moves or redesigns decoys to sit on likely paths.')}
''', kw=['red team', 'blue team', 'purple team', 'decoy testing'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows what a honeypot is and why decoy alerts are trustworthy. A student places honeytokens and runs OpenCanary. A professional runs deception across a company and ties it to response playbooks. An expert designs engagement operations with MITRE Engage and learns from intruders safely.')}
{ladder(
    '<p>What decoys are, The Cuckoo’s Egg, why false alarms are rare.</p>',
    '<p>Canarytokens, OpenCanary, a honey account, SIEM alerts.</p>',
    '<p>Decoy placement on likely paths, unique tokens, a private register, response playbooks.</p>',
    '<p>MITRE Engage planning, high interaction environments with legal review, research honeynets.</p>')}
{grow('Explain why decoys give trustworthy alerts.', 'Set up honeytokens and a decoy server.', 'Run a deception programme.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: honest users never touch decoys, so alerts are trustworthy. Clifford Stoll used decoy files in 1986.',
    '<b>Kinds</b>: low and high interaction honeypots, honeytokens, honey accounts, honeynets.',
    '<b>Place</b>: on likely paths, believable, unique per placement, connected to the SIEM, recorded privately.',
    '<b>Accounts</b>: unused AD accounts with attractive names and no rights, alerts on 4624, 4625, 4768, 4769.',
    '<b>Internet honeypots</b>: Cowrie and T-Pot teach what scanners try. Isolate them, never hack back, check privacy rules.',
    '<b>Plan</b>: MITRE Engage. Decoys add to rules, they do not replace them.'],
    'SOC 2.1: incident response.')}
{files('Two tasks: a decoy odds calculator and a honeytoken lookup.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a honeypot?', ['A sweet jar', 'A decoy system that records anyone who touches it', 'A backup server', 'A firewall'], 1, 'Decoy.', 'Honest users have no reason to use it.')
K.quiz('e', 'Why are decoy alerts usually trustworthy?', ['They are loud', 'Nobody honest ever needs to touch a decoy', 'They use AI', 'They are expensive'], 1, 'No legitimate use.', 'False alarms are very rare.')
K.quiz('e', 'What is a honeytoken?', ['A cryptocurrency', 'A small bait item such as a fake key or document that alerts when used', 'A password manager', 'A VPN'], 1, 'Bait.', 'Canarytokens.org makes them free.')
K.quiz('e', 'What did Clifford Stoll first notice in 1986?', ['A virus', 'A 75 cent difference in computer accounts', 'A broken disk', 'A power cut'], 1, 'Small difference.', 'It led to an international intruder.')
K.quiz('m', 'What is a honey account?', ['A shared admin account', 'A directory account nobody uses, so any use is an alert', 'A guest account', 'A service account in daily use'], 1, 'Unused.', 'Give it no real rights.')
K.quiz('m', 'Why give every honeytoken placement a unique value?', ['For fun', 'So the alert also tells you where the token was found', 'To use more disk', 'It is required by law'], 1, 'Location.', 'Shows which file or share leaked.')
K.quiz('m', 'Where should internet honeypots run?', ['On the company network', 'On separate, isolated machines or cloud accounts', 'On laptops', 'On domain controllers'], 1, 'Isolated.', 'They attract attackers by design.')
K.quiz('m', 'What is the difference between low and high interaction honeypots?', ['Price only', 'Low pretends and records attempts, high is a real system that lets intruders do more', 'None', 'High is faster'], 1, 'Depth.', 'High interaction needs careful isolation.')
K.quiz('m', 'What is OpenCanary?', ['A bird', 'An open source low interaction honeypot', 'A SIEM', 'An antivirus'], 1, 'Open source decoy.', 'From Thinkst.')
K.quiz('h', 'With 10 decoys in 200 hosts, does visiting more hosts make detection more or less likely?', ['Less', 'More', 'No change', 'Impossible to say'], 1, 'More chances.', 'The odds program shows it.')
K.quiz('h', 'Which framework helps plan deception and denial activities?', ['OWASP Top 10', 'MITRE Engage', 'PCI DSS', 'ISO 9001'], 1, 'MITRE.', 'Successor to MITRE Shield.')
K.quiz('h', 'Should a honeypot be used to attack the attacker back?', ['Yes, always', 'No, never, and check legal and privacy rules first', 'Only on weekends', 'Only if they attack first'], 1, 'No hack back.', 'It is illegal in most places.')
K.quiz('x', 'What lesson do internet honeypots give for real servers?', ['Use short passwords', 'Disable root and default accounts and use keys only, because those are guessed constantly', 'Open more ports', 'Turn off logging'], 1, 'Constant guessing.', 'Cowrie logs show root, admin and pi tried all day.')
K.quiz('x', 'Which book tells the story of the 1986 Berkeley intrusion?', ['The Phoenix Project', 'The Cuckoo’s Egg', 'Hamlet', 'Snow Crash'], 1, 'A bird’s egg.', 'Written by Clifford Stoll, 1989.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A decoy alerted 3 times and all 3 were real. What is its precision as a percent?', '100', '3 / 3.', ['Real: 3.', 'Alerts: 3.', eq('100%')], check=100)
K.calc('e', 'A company places 4 honeytokens in each of 5 departments. How many tokens?', '20', '4 &times; 5.', ['Per department: 4.', 'Departments: 5.', eq('20 tokens')], check=20)
K.calc('e', '10 decoys among 200 hosts. What percent of hosts are decoys?', '5', '10 / 200.', ['Decoys: 10.', '/ 200 = 0.05.', eq('5%')], check=5)
K.calc('m', 'With 1 decoy in 10 hosts, an intruder visits 1 host at random. Chance it is the decoy, as a percent?', '10', '1 / 10.', ['Decoys: 1.', 'Hosts: 10.', eq('10%')], check=10)
K.calc('m', 'With 1 decoy in 10 hosts and 2 random visits (no repeats), chance of missing it? Give a percent.', '80', '(9/10) &times; (8/9).', ['First visit misses: 9/10.', 'Second misses: 8/9.', eq('8/10 = 80%')], check=80)
K.calc('m', 'So the chance of touching the decoy in those 2 visits is what percent?', '20', '100 &minus; 80.', ['Miss: 80%.', 'Touch: the rest.', eq('20%')], check=20)
K.calc('h', 'N = 200, d = 10, m = 20 random visits. Chance of touching at least one decoy, as a whole percent?', '66', '1 &minus; C(190, 20) / C(200, 20).', ['Compute C(190, 20) / C(200, 20) &asymp; 0.34.', 'Subtract from 1.', eq('&asymp; 66%')], check=round((1 - __import__('math').comb(190, 20) / __import__('math').comb(200, 20)) * 100))
K.calc('h', 'A behaviour rule raised 400 alerts with 6 real. Decoys raised 5 with 5 real. Together, what share of all alerts were real? Round to a whole percent.', '3', '11 / 405.', ['Real: 6 + 5 = 11.', 'Alerts: 405.', eq('11 / 405 &asymp; 2.7%, about 3%')], check=round(11 / 405 * 100))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('decoyodds', 'e', 'A decoy odds calculator',
         '<p>Write <code>chance(N, d, m)</code> that returns the probability, rounded to 3 decimals, that m distinct hosts chosen at random from N include at least one of the d decoys. Use <code>math.comb</code>.</p>',
         '''
import math

def chance(N, d, m):
    # your code here
    pass
''', [('chance(10, 1, 1)', 0.1), ('chance(10, 1, 2)', 0.2), ('chance(10, 0, 5)', 0.0), ('chance(200, 10, 20)', 0.66)],
         '''
import math

def chance(N, d, m):
    return round(1 - math.comb(N - d, m) / math.comb(N, m), 3)
''', 'The chance of missing every decoy is C(N &minus; d, m) / C(N, m).', '<p>Use it to decide how many decoys are worth placing.</p>')
K.assign('tokenlookup', 'm', 'A honeytoken lookup',
         '<p>Write <code>where(tokens, log_lines)</code>. tokens maps token strings to placement descriptions. Return a list of placements, in log order and without repeats, for every token that appears anywhere inside a log line.</p>',
         '''
def where(tokens, log_lines):
    # your code here
    pass
''', [('where({"TOK1": "share A", "TOK2": "repo B"}, ["x TOK2 y", "nothing", "TOK2 again", "TOK1"])', ['repo B', 'share A']),
      ('where({"TOK1": "share A"}, ["clean"])', []),
      ('where({}, ["TOK1"])', [])],
         '''
def where(tokens, log_lines):
    out = []
    for line in log_lines:
        for tok, place in tokens.items():
            if tok in line and place not in out:
                out.append(place)
    return out
''', 'Check every token against every line, and keep a list of places already added.', '<p>This is how a unique token tells you exactly which copy leaked.</p>')

K.must('Why', 'Decoys have no honest use, so alerts are trustworthy. Clifford Stoll, 1986, 75 cents, decoy files, The Cuckoo’s Egg.')
K.must('Kinds', 'Low and high interaction honeypots, honeytokens (fake keys, documents, rows), honey accounts, honeynets.')
K.must('Placement', 'On likely intruder paths, believable, unique per placement, wired to the SIEM, recorded in a private register. Odds: 1 &minus; C(N &minus; d, m) / C(N, m).')
K.must('Tools', 'Canarytokens, OpenCanary, Defender for Identity honeytokens, Cowrie and T-Pot for internet honeypots, isolated and legal.')
K.must('Plan', 'MITRE Engage. Never hack back. Decoys add to behaviour rules, not replace them.')

T = K.topic(
    slug='eh-deception', topic='eh-deception', step=(1, 'Seeing and detecting', 'eh-s1', 'Collecting logs in a SIEM, writing detection rules with Sigma, hunting for threats and setting traps with deception.', 'Security operations'),
    title='Deception: honeypots, honeytokens and honey accounts that catch intruders early', short='Deception', badge='1.4', minutes=70,
    lead='How defenders set traps that honest users never touch: the Cuckoo’s Egg story, kinds of decoys, where to place them and the maths of being found, honey accounts, internet honeypots, MITRE Engage and a free decoy lab.',
    desc='deception, honeypot, honeytoken, canary token, honey account, OpenCanary, Canarytokens, Cowrie, T-Pot, MITRE Engage, Clifford Stoll, Cuckoo’s Egg, decoy placement, high confidence alerts',
    summary='Why deception works, kinds of decoys, placement and odds, honey accounts, internet honeypots, MITRE Engage, a lab and team roles.',
    keywords=['deception', 'honeypot', 'honeytoken', 'honey account', 'OpenCanary', 'MITRE Engage'],
    recap='<p>Place believable, unique decoys on likely paths, wire them to the SIEM, respond to every touch at once, and keep internet honeypots isolated and legal.</p>',
    added='2026-12-02')
