# Security Operations 1.1: logging, monitoring and the SIEM. Checked against RFC 3164 and RFC 5424 (syslog), the
# Microsoft Windows security auditing event reference (4624, 4625, 4672, 4688, 4720, 1102), the Sigma project
# specification (Roth and Patzke, 2017), MITRE ATT&CK techniques T1110, T1078 and T1685.005 (T1070.001 before version 19), NIST SP 800-92 Guide to
# Computer Security Log Management (2006), Axelsson, The Base-Rate Fallacy and its Implications for the Difficulty of
# Intrusion Detection (ACM CCS 1999), Schneier and Kelsey, Secure Audit Logs to Support Computer Forensics (1998),
# PCI DSS v4.0 requirement 10, CERT-In Directions of 28 April 2022, and public reports on the Target (2013) and
# Equifax (2017) breaches.
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, safe, attack

chapter('cy-siem')
K = Kit()

K.code('parse_logs', r'''
# Turn log lines from three different systems into one common shape (a dictionary with the same keys)
import json
import re

RAW_LINES = [
    "Nov 15 09:12:04 web1 sshd[811]: Failed password for root from 203.0.113.9 port 52144 ssh2",
    "EventID=4625 Time=2026-11-15T09:12:09Z Account=asha Source=203.0.113.9 Host=PC-22",
    '{"ts": "2026-11-15T09:12:30Z", "event": "login", "user": "asha", "ip": "203.0.113.9", "ok": true}',
    "Nov 15 09:14:40 web1 sshd[815]: Accepted password for deploy from 10.0.0.5 port 50001 ssh2",
]

SSH_PATTERN = re.compile(r"(\w+ +\d+ [\d:]+) (\S+) sshd\[\d+\]: (Failed|Accepted) password for (\S+) from (\S+)")


def parse(line):
    """Return one event as a dictionary, or None if we do not know this format."""
    match = SSH_PATTERN.search(line)
    if match:
        time, host, word, user, ip = match.groups()
        result = "failure" if word == "Failed" else "success"
        return {"time": time, "host": host, "user": user, "ip": ip, "action": "logon", "outcome": result, "source": "sshd"}
    if line.startswith("EventID="):
        fields = dict(part.split("=", 1) for part in line.split())
        result = "failure" if fields["EventID"] == "4625" else "success"   # 4625 failed logon, 4624 success
        return {"time": fields["Time"], "host": fields["Host"], "user": fields["Account"], "ip": fields["Source"],
                "action": "logon", "outcome": result, "source": "windows"}
    if line.startswith("{"):
        data = json.loads(line)
        result = "success" if data["ok"] else "failure"
        return {"time": data["ts"], "host": "shop-app", "user": data["user"], "ip": data["ip"],
                "action": "logon", "outcome": result, "source": "webapp"}
    return None


events = []
for line in RAW_LINES:
    event = parse(line)
    events.append(event)
    print(f"{event['source']:8} {event['user']:7} {event['ip']:12} {event['outcome']}")

# Now one simple search works across every source
bad_ip = "203.0.113.9"
hits = [e for e in events if e["ip"] == bad_ip]
print(f"\nEvents from {bad_ip}: {len(hits)}")
for e in hits:
    print("   ", e["source"], e["user"], e["outcome"])
''')

K.code('brute_rule', r'''
# A detection rule: alert when one source IP has N or more failed logins inside W minutes.
# A second rule: a success from the same IP soon after that alert means the guessing may have worked.
from collections import defaultdict, deque

N = 5      # how many failures
W = 5      # inside how many minutes

# (minute, source ip, user, outcome) in time order
events = [
    (1, "198.51.100.4", "ravi", "failure"),
    (4, "198.51.100.4", "ravi", "success"),           # one typo, then fine: normal
    (10, "203.0.113.9", "admin", "failure"),
    (11, "203.0.113.9", "admin", "failure"),
    (11, "203.0.113.9", "root", "failure"),
    (12, "203.0.113.9", "admin", "failure"),
    (12, "203.0.113.9", "test", "failure"),
    (13, "203.0.113.9", "admin", "failure"),
    (15, "203.0.113.9", "admin", "success"),          # guessed it
]

recent = defaultdict(deque)     # ip -> minutes of recent failures
alerted = {}                    # ip -> minute of the alert

for minute, ip, user, outcome in events:
    window = recent[ip]
    while window and window[0] <= minute - W:      # forget failures older than W minutes
        window.popleft()
    if outcome == "failure":
        window.append(minute)
        if len(window) >= N and ip not in alerted:
            alerted[ip] = minute
            print(f"minute {minute:2}: ALERT brute force from {ip}, {len(window)} failures in {W} minutes")
    elif ip in alerted:
        print(f"minute {minute:2}: CRITICAL {ip} logged in as {user} after a brute force alert. Lock the account now.")

print("\nIPs alerted:", list(alerted))
print("The single typo from 198.51.100.4 raised nothing, which is what we want.")
''')

K.code('sigma_rule', r'''
# A rule written as data, in the spirit of Sigma: the same rule can be turned into a search for any SIEM.
# This one looks for the Windows security log being cleared (event 1102), a common step to hide an attack.
RULE = {
    "title": "Security event log cleared",
    "attack_technique": "T1685.005 Disable or Modify Tools: Clear Windows Event Logs",
    "level": "high",
    "selection": {"source": "windows", "EventID": "1102"},
    "filter_admin_tool": {"user": "backup-svc"},          # a known, approved job that rotates logs
    "condition": "selection and not filter_admin_tool",
}

events = [
    {"source": "windows", "EventID": "4624", "user": "asha", "host": "PC-22"},
    {"source": "windows", "EventID": "1102", "user": "backup-svc", "host": "DC-1"},
    {"source": "windows", "EventID": "1102", "user": "asha", "host": "PC-22"},
    {"source": "linux", "EventID": "1102", "user": "root", "host": "web1"},
]


def matches(event, block):
    """True if every field in the block has the same value in the event."""
    for field, value in block.items():
        if event.get(field) != value:
            return False
    return True


def rule_fires(event, rule):
    selected = matches(event, rule["selection"])
    filtered = matches(event, rule["filter_admin_tool"])
    return selected and not filtered        # the condition written in the rule


for event in events:
    if rule_fires(event, RULE):
        print(f"[{RULE['level']}] {RULE['title']} on {event['host']} by {event['user']}")
        print(f"        maps to MITRE ATT&CK {RULE['attack_technique']}")
print("The approved backup job and the Linux event did not fire, so the rule stays quiet when it should.")
''')

K.code('impossible_travel', r'''
# Impossible travel: two logins by the same user, too far apart to fly between in the time given
import math

def distance_km(lat1, lon1, lat2, lon2):
    """Great circle distance with the haversine formula. Earth radius 6371 km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    d_lat = p2 - p1
    d_lon = math.radians(lon2 - lon1)
    h = math.sin(d_lat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(d_lon / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))

CITY = {"Mumbai": (19.0760, 72.8777), "Delhi": (28.6139, 77.2090), "London": (51.5074, -0.1278)}
MAX_SPEED = 900          # km per hour, roughly a passenger jet

# (user, hour of the day, city where the IP address is located)
logins = [
    ("meena", 9.0, "Mumbai"),
    ("meena", 12.5, "Delhi"),     # a morning flight: possible
    ("meena", 13.0, "London"),    # half an hour later: impossible
]

for (u1, t1, c1), (u2, t2, c2) in zip(logins, logins[1:]):
    km = distance_km(*CITY[c1], *CITY[c2])
    hours = t2 - t1
    speed = km / hours
    verdict = "IMPOSSIBLE, alert" if speed > MAX_SPEED else "possible"
    print(f"{u1}: {c1} -> {c2}  {km:7.1f} km in {hours:.1f} h = {speed:8.1f} km/h  {verdict}")

print("\nBefore alerting, check for a VPN or a company proxy. They make a user appear in another city.")
''')

K.code('base_rate', r'''
# The base rate fallacy: what share of alerts are real attacks? (Bayes' rule)
TOTAL = 1_000_000

def precision(attacks, detection_rate, false_alarm_rate):
    true_alerts = attacks * detection_rate
    false_alerts = (TOTAL - attacks) * false_alarm_rate
    return true_alerts, false_alerts, true_alerts / (true_alerts + false_alerts)

print("attacks  detect  false alarm   true   false   precision")
for attacks, det, fa in [(100, 0.99, 0.01), (100, 0.99, 0.001), (100, 0.99, 0.0001), (10000, 0.99, 0.01), (100, 0.50, 0.0001)]:
    tp, fp, p = precision(attacks, det, fa)
    print(f"{attacks:7}  {det:6.2f}  {fa:11.4f}  {tp:5.0f}  {fp:6.0f}   {p:9.4f}")

print("\nLesson: when attacks are rare, cutting false alarms helps far more than catching a few more attacks.")
''')

K.code('hash_chain', r'''
# A tamper evident log: each record stores HMAC(key, previous tag + text). Change or delete one line and
# the check fails at that point. The key lives on a separate server, so the intruder cannot rebuild the tags.
import hashlib
import hmac

KEY = b"kept-on-the-log-server"     # in real life: a secret from a vault, never in code

def tag(prev, text):
    return hmac.new(KEY, (prev + "|" + text).encode(), hashlib.sha256).hexdigest()[:12]

def write_log(lines):
    records, prev = [], "start"
    for text in lines:
        prev = tag(prev, text)
        records.append([text, prev])
    return records

def first_broken(records):
    prev = "start"
    for i, (text, stored) in enumerate(records):
        if tag(prev, text) != stored:
            return i + 1                    # line number, counting from 1
        prev = stored
    return None

log = write_log(["09:00 asha logged in", "09:05 asha opened payroll.xlsx",
                 "09:07 asha exported 900 rows", "09:09 asha deleted export.csv", "09:10 asha logged out"])
print("untouched log, first broken line:", first_broken(log))

edited = [r[:] for r in log]
edited[2][0] = "09:07 asha exported 9 rows"
print("after editing line 3, first broken line:", first_broken(edited))

deleted = log[:3] + log[4:]
print("after deleting line 4, first broken line:", first_broken(deleted))
''')

K.lesson('idea', 'Why we log, and what a SIEM does', f'''
<h3>The night porter&rsquo;s book</h3>
<p>In a small hotel the night porter keeps a book. 23:10, room 14 came back, has no key, let in. 01:40, taxi for room 6. 02:15, the cellar door was open, closed it. 02:50, the cellar door was open again. Each line on its own is dull. Nobody would print it in a newspaper. But anyone who reads the last two lines one after the other puts on his shoes and goes down to the cellar.</p>
<h3>Every computer keeps one too</h3>
<p>Computers keep such a book as well. Every time somebody logs in, opens a file, starts a program or sends data out, the system can write one line about it: when, who, from where, what, and whether it worked. This book is called a log. A single laptop fills a few thousand lines on a normal day. A company with some thousands of machines fills billions.</p>
<p>And that is where the trouble starts. The porter has one book and one night. The company has five thousand books, all being written at the same moment, in twenty different handwritings, and the cellar door is in one book while the man with the crowbar is in another.</p>
<p>So one reader is needed for all of them. It is a system that does four things: it collects the lines from everywhere, it brings them into the same form, it keeps them where nobody can tear out a page, and it asks the same questions of them day and night. This system is called a SIEM, short for security information and event management. Two analysts at Gartner, Mark Nicolett and Amrit Williams, gave it the name in 2005. Before that there had been two separate things: archives for reports, and screens for watching live. The SIEM joined them.</p>
{wwh('A <b>log</b> is a line a system writes when something happens. A <b>SIEM</b> collects logs from every system, puts them into one shape, keeps them safe and runs detection rules on them.',
     'Attacks leave traces. Without logs you cannot spot an attack while it happens, find out what happened afterwards, or prove it to a court or a regulator.',
     'Agents and collectors send logs to the SIEM. It parses each line into fields, adds context such as who owns an IP, stores everything with the right time, and checks rules. Matches become alerts for analysts.')}
<p>Here is the way of one line, from the wrong password to the person who looks at it:</p>
{steps('The journey of one log line', [
    'A user types a wrong password on a server. The SSH service writes a line to the system log.',
    'A small agent on the server, such as a forwarder, reads the new line and sends it over an encrypted link to the SIEM.',
    'The SIEM parses the line into fields: time, host, user, source IP, action and outcome.',
    'It adds context: the IP belongs to a foreign hosting company, and the user is an administrator.',
    'Detection rules check the event together with recent events. Five failures in five minutes from one IP fire an alert.',
    'An analyst sees the alert, looks at the related events and decides what to do. The raw line is stored for months in case it is needed later.'])}
<h3>When one link in the chain is missing</h3>
<p>Two cases show what happens when one link in this chain is missing. At the American retailer Target in 2013, the security tools did notice the malware and did raise alerts. Nobody acted on them. The data of about 40 million payment cards was gone. At Equifax in 2017, a device that was supposed to look into the encrypted traffic had been blind for months, because a certificate had expired. When it was finally renewed, the suspicious traffic was visible almost at once. The attackers had been inside for 76 days by then.</p>
<p>In the first case the line was there and nobody read it. In the second case the line was never written. Those are the two ways a log can fail, and the whole chapter is about preventing them.</p>
{safe('Every program in this chapter reads made up log lines written inside the program. To practise on real logs, use your own laptop, for example the Linux journal with journalctl or the Windows Event Viewer, or free practice data sets such as the Splunk Boss of the SOC data.')}
{src('NIST SP 800-92 Guide to Computer Security Log Management (2006), Gartner (Nicolett and Williams, 2005), RFC 3164 and RFC 5424 (syslog), Microsoft Windows security auditing reference, US Senate Commerce Committee report on the Target breach (2014), US GAO report on the Equifax breach (GAO-18-559, 2018), PCI DSS v4.0 requirement 10, CERT-In Directions under section 70B of the IT Act (28 April 2022).')}
''', kw=['log', 'SIEM', 'security information and event management', 'Gartner', 'Splunk', 'Microsoft Sentinel', 'QRadar', 'Elastic', 'Wazuh', 'Target breach', 'Equifax', 'CERT-In', 'log retention', 'NIST SP 800-92'])

K.lesson('sources', 'What to log: the sources and the events that matter', f'''
<h3>Four hundred hours of the cat</h3>
<p>A family moves into a house and wants to know what goes on there while everyone is out. The father suggests a camera in every room. After three days there are four hundred hours of film, mostly of the cat. Nobody watches it. In the end three small things stay: a contact on the front door, a contact on the back door, and a note by the telephone of who called. That is enough to answer almost every question they ever had.</p>
<p>It is the same with logs. You could write down everything. But every line costs storage, and every useless line makes it harder to find the useful one. So you first ask which questions you will have on a bad day, and then you write down what answers them.</p>
<h3>Five places where the answers are</h3>
<p>Five places answer most of the questions:</p>
<ul><li>Identity. Who logged in, who failed, who got a new password, who suddenly became an administrator. These are the front door contacts.</li><li>Endpoints, which means laptops and servers. Which program started, which service was installed, and whether somebody has emptied the log.</li><li>The network. Which connections were let through, which were refused, which names were looked up.</li><li>The cloud. Who changed what in the console.</li><li>The applications themselves. Payments, admin actions, errors.</li></ul>
{table(['Source', 'Key events', 'What they help catch'], [
    ['Identity (Active Directory, Entra ID, Okta)', 'Logon success 4624, failure 4625, admin logon 4672, new account 4720, MFA prompts', 'Password guessing, stolen accounts, new back door accounts'],
    ['Endpoints (Windows, Linux, macOS)', 'Process start 4688 or Sysmon 1, service install, log cleared 1102, PowerShell script logs', 'Malware running, persistence, hiding tracks'],
    ['Network', 'Firewall allow and deny, DNS queries, proxy URLs, VPN logins', 'Command and control traffic, data leaving, scans'],
    ['Cloud', 'AWS CloudTrail, Azure activity log, Google Cloud audit logs', 'Risky changes, public buckets, stolen API keys'],
    ['Applications', 'Logins, payments, admin actions, errors', 'Fraud, abuse of features, injection attempts']])}
<p>The numbers in the table come from Windows. Each kind of event has one: 4624 is a login that worked, 4625 a login that failed, 1102 means that somebody has cleared the security log. Analysts know a dozen of them by heart, the way a pharmacist knows the drawers. Linux and most network devices write syslog instead, a simple line format that Eric Allman originally made in the 1980s for a mail program, and which then stayed.</p>
<p>Number 1102 deserves a second look. On most machines it hardly ever occurs in normal work. A burglar who wipes the floor before he leaves takes his footprints with him, but the freshly wiped floor in an otherwise dusty house is a trace too.</p>
<h3>How much is that?</h3>
<p>Before you connect a source, you do the sum. A middle sized company with 2,000 events per second does not sound like much. A day has 86,400 seconds.</p>
{fxs(fx('Log volume', 'events per day = events per second &times; 86400', '2000 events per second is 172800000 events a day.', key=True),
     fx('Storage', 'bytes = events &times; average size &times; days kept', '172.8 million events of 500 bytes for 180 days is about 15.6 TB before compression.'))}
<p>172.8 million lines a day. At 500 bytes each that is 86.4 gigabytes, and if you keep them for 180 days, about 15.6 terabytes. Compression brings it down a good deal, because log lines resemble one another. But many SIEM products charge by the amount that comes in. So the question &ldquo;do we really need every allowed connection of the printer&rdquo; is a question about money.</p>
<h3>What never goes into a log</h3>
<p>And one thing never belongs in there:</p>
{note('Never log secrets. Passwords, full card numbers, session tokens and private keys must not appear in logs, because logs are read by many people and kept for a long time.', 'warn')}
<p>It happens more easily than you think. A developer looks for a fault and writes the whole login request into the log, including the password. The fault is found, the line stays. Now the passwords of all customers are in a file that forty people may read and that is kept for half a year.</p>
''', kw=['log sources', 'Windows event ID', '4624', '4625', '4672', '4688', '4720', '1102', 'Sysmon', 'syslog', 'RFC 5424', 'Eric Allman', 'NTP', 'CloudTrail', 'DNS logs', 'log volume'])

K.lesson('parse', 'Parsing and normalising: one shape for every log', f'''
<h3>Four recipe books</h3>
<p>A grandmother leaves four recipe books. In the first one it says &ldquo;a cup of flour&rdquo;. In the second &ldquo;250 g flour&rdquo;. In the third &ldquo;flour, as much as it takes&rdquo;. In the fourth the recipe is in Hungarian. Her granddaughter wants to know in which recipes there is more flour than sugar. She cannot ask that of the books. First she has to sit down and make a table: name of the dish, flour in grams, sugar in grams. After that the question takes two seconds.</p>
<h3>The same stranger under three names</h3>
<p>Every product writes its log in its own way. The Linux login service writes a sentence. Windows writes an event with numbered fields. A web app writes JSON. A firewall writes short codes. All four may have seen the same stranger, and yet you cannot search for him, because in one line he is called &ldquo;from&rdquo;, in the next &ldquo;IpAddress&rdquo; and in the third &ldquo;src&rdquo;.</p>
<p>Breaking a line into its parts is called parsing. Bringing the parts into the same fields everywhere is called normalising. The agreed list of fields is a schema. There are ready made ones: the Elastic Common Schema, the Common Information Model of Splunk, and OCSF, which AWS, Splunk and others began in 2022 so that not everyone invents his own.</p>
{viz('cylogparse')}
<h3>Four lines, one table</h3>
<p>Play it and watch the address 203.0.113.9. In step 2 it is in the table for the first time, as a failed login for <code>root</code> on a Linux server. In step 4 it appears again, as a failed login for <code>asha</code> on Windows. In step 6 for the third time, and now the outcome is a success, in the web app. Line 4 comes from the firewall and has a different address, 10.0.0.22. In step 9 all four stand below one another, and a single search tells the story: somebody tried root, tried Asha, and then got in as Asha.</p>
<p>None of the three systems knew that. The Linux server saw one wrong password. Windows saw one wrong password. The web app saw a perfectly normal login.</p>
{run('parse_logs')}
<p>The program does the same with four lines of its own. The result is four short rows with the same columns: source, user, address, outcome. Then the question: everything from 203.0.113.9. The answer is 3 events, <code>sshd root failure</code>, <code>windows asha failure</code>, <code>webapp asha success</code>. The fourth row, <code>deploy</code> from 10.0.0.5, is a normal machine at work and is not in the list.</p>
<p>For cutting up the text it uses patterns:</p>
{deep('Regular expressions in one minute', '<p>A regular expression is a pattern. <code>\\d+</code> means one or more digits, <code>\\S+</code> means one or more characters that are not spaces, and brackets <code>( )</code> capture the part we want to keep. The pattern in the program, <code>Failed password for (\\S+) from (\\S+)</code>, captures the user and the IP from an SSH log line. Write patterns that are strict enough not to grab the wrong text, and test them on real samples.</p>')}
<h3>What the line did not know</h3>
<p>Once the line is in the table, you can add what it did not know itself. In which country is this address. Is it on a list of known bad ones. In which department does Asha work. How important is this server. This is called enrichment, and it turns &ldquo;a failed login&rdquo; into &ldquo;a failed login on the payroll server from a hosting company abroad&rdquo;.</p>
<h3>When the parser breaks</h3>
<p>Now the unpleasant part. A product gets an update, and after the update it writes <code>source_ip</code> instead of <code>src</code>. The parser finds nothing. It does not complain, it just leaves the field empty. From this day on every rule that asks for the address is silent, and silence looks exactly like peace. That is why good teams have a rule about the rules: if a source that sends ten thousand lines an hour suddenly sends none, or suddenly only empty fields, that is an alert as well.</p>
{note('Keep the raw line as well as the parsed fields. If the parser was wrong, you can parse the raw line again later, and courts often want the original record.')}
<p>The granddaughter does not throw away the recipe books after she has made her table either. Perhaps she misread one of the cups.</p>
''', kw=['parsing', 'normalisation', 'schema', 'Elastic Common Schema', 'CIM', 'OCSF', 'regular expression', 'enrichment', 'geo IP', 'threat intelligence lookup'])

K.lesson('rules', 'Detection rules: thresholds, correlation and Sigma', f'''
<h3>The lifeguard&rsquo;s questions</h3>
<p>A lifeguard on a beach does not look at every swimmer all the time. He has a few fixed questions in his head. Is somebody beyond the buoys? That is one look, yes or no. Has the same child gone under three times within a minute? For that he has to count and remember. Has the wind turned and is there an air mattress out there? For that he has to put two things together. None of the two would be bad on its own.</p>
<p>Detection rules come in exactly these three kinds.</p>
<p>The match is the simplest. &ldquo;Tell me when event 1102 occurs.&rdquo; One line, one alert.</p>
<p>The threshold in a time window counts. &ldquo;Tell me when the same address fails to log in five times within five minutes.&rdquo; The window slides along: at every moment you look back five minutes, and whatever is older falls out at the back. The collection of attacker techniques by MITRE, called ATT&CK, lists this guessing under T1110, Brute Force.</p>
<p>The correlation joins two events that are harmless on their own. &ldquo;Tell me when an address that has just triggered the guessing rule then logs in successfully.&rdquo; Five failures are annoying. Five failures and then a success is a stranger in the house.</p>
{viz('cybrute')}
<h3>The hasty one and the patient one</h3>
<p>Three addresses take part. Leave N at 5 and the window at 5 minutes and press play. Source A fails once in minute 1 and gets in in minute 4. That is somebody with a typo. Source C begins in minute 10 and fails again and again, and in minute 12 the count is 5: alert. In minute 15 C logs in successfully. That is the line where you get up from your chair.</p>
<p>And then there is B. B fails in minute 3, 14, 22, 27, 33, 38 and 44. The count for B never gets above 1 in a window of five minutes, because by the time the next try comes the last one has long fallen out. B is patient. This is called low and slow. Now set the window to 60 minutes and play again. B is caught, because all its tries now lie in the same window. Then try N = 2. The alerts begin much earlier, and so do the ones for people who simply mistype.</p>
{run('brute_rule')}
<p>The program has both rules in it. In minute 12 it reports 5 failures in 5 minutes from 203.0.113.9. In minute 15 comes the second one, marked <code>CRITICAL</code>: the same address has logged in as <code>admin</code>. And it also says what it did not report. 198.51.100.4 had one typo and stayed quiet. That a rule keeps quiet at the right moment is worth just as much as that it speaks up.</p>
{fxs(fx('Sliding window count', 'count(t) = number of failures with t &minus; W &lt; time &le; t', 'At minute 13 with W = 5, failures at minutes 10, 11, 11, 12, 12 and 13 are inside: count 6.', key=True),
     fx('Chance that a normal user trips the rule', 'P(X &ge; N) = 1 &minus; &Sigma;<sub>k=0</sub><sup>N&minus;1</sup> e<sup>&minus;&lambda;</sup> &lambda;<sup>k</sup> / k!', 'If normal users average &lambda; = 2 failures in a window, P(X &ge; 5) is about 0.053. This Poisson model helps pick N.', key=True))}
<p>The first card is the counting. At minute 13 the window reaches back to just after minute 8. In it are the failures of minute 10, 11, 11, 12, 12 and 13, which makes 6.</p>
<p>The second card answers the question of which N is sensible. Suppose people normally mistype twice in such a window, on average. How often will somebody reach five by pure clumsiness? The calculation says about 0.053, so five times in a hundred. With ten thousand windows a day that would be 530 false alarms. With N = 5 you would then be in trouble, and you would either raise N or look only at addresses from outside. If the average is 0.2 instead, five failures by chance are so rare that you can almost forget them. So first you measure what is normal, and then you choose the number.</p>
<h3>Writing rules so that others can use them</h3>
<p>In 2017 Florian Roth and Thomas Patzke started Sigma. Until then every SIEM had its own query language, and a good rule for one was useless for the other. Sigma is a plain text format, like sheet music: everybody who can read it plays the piece on his own instrument. A converter turns the Sigma rule into a search for the SIEM in question.</p>
{run('sigma_rule')}
<p>The rule looks for a cleared security log. It fires once, on PC-22, by the user asha, severity high, and it gives the number T1685.005 of the ATT&CK collection. Two other events stayed quiet: the backup job, which is allowed to do this at night and is therefore in the filter, and an event from a Linux machine that has nothing to do with it. Selection, filter, condition: three parts, and every one of them can be read aloud.</p>
{attack([
    ['Guess many passwords on one account fast', 'Threshold rule per account and per IP, account lockout or slow down, MFA'],
    ['Try one common password on many accounts (password spraying)', 'Count distinct accounts failed per IP, not only failures per account'],
    ['Guess slowly, one try every few minutes', 'Longer windows such as 60 minutes or a day, and baselines per user'],
    ['Clear the event log to hide', 'Rule on event 1102, and forward logs off the machine at once']])}
<p>Look at the second row. A burglar who tries one key on three hundred doors never fails five times at the same door. If you count per door you see nothing. If you count per burglar, you see three hundred. It is the same data, just counted by a different column.</p>
''', kw=['detection rule', 'threshold', 'sliding window', 'correlation', 'brute force', 'T1110', 'T1078', 'password spraying', 'low and slow', 'Sigma', 'Florian Roth', 'MITRE ATT&CK', 'Poisson'])

K.lesson('travel', 'Impossible travel and behaviour baselines', f'''
<h3>The shutters of number 9</h3>
<p>A postwoman has been doing the same round for eleven years. One morning the shutters of number 9 are closed at half past ten. That is not forbidden. There is no rule against closed shutters. But Mrs. Horák from number 9 opens them at seven, every day, for eleven years. The postwoman rings the bell.</p>
<p>She did not recognise something bad. She recognised something unusual for this house. At number 12, where the students live, closed shutters at half past ten mean nothing at all.</p>
<h3>From Mumbai to London in half an hour</h3>
<p>There are rules like that too, and the best known is called impossible travel. Meena logs in from Mumbai at nine. Half an hour later Meena logs in from London. Both passwords were right. Each login on its own is fine. But no person gets from Mumbai to London in half an hour. So either somebody else has her password, or something is hiding where she really is.</p>
<p>You work it out in three steps. Look up where the two addresses are. Work out the distance across the curved Earth. Divide by the time.</p>
{fxs(fx('Haversine distance', 'd = 2R &middot; arcsin &radic;( sin<sup>2</sup>(&Delta;&phi;/2) + cos &phi;<sub>1</sub> cos &phi;<sub>2</sub> sin<sup>2</sup>(&Delta;&lambda;/2) )', '&phi; is latitude and &lambda; is longitude, in radians. R = 6371 km. Mumbai to London is about 7192 km.', key=True),
     fx('Travel speed', 'v = d / &Delta;t', '7192 km in 0.5 hours is about 14383 km per hour, far above 900.', key=True))}
<p>The first formula looks frightening and only does one thing: from two pairs of latitude and longitude it makes the distance along the ground. For Mumbai and London that is about 7,192 km. Divided by half an hour, about 14,383 km/h. A passenger jet flies at about 900. So the second line of the calculation is the one that decides, and it is a division.</p>
{run('impossible_travel')}
<p>Here Meena has been to Delhi in the morning. Mumbai to Delhi, 1,148.1 km in 3.5 hours, makes 328 km/h. Possible, she took a plane. Then half an hour later London: 6,711.2 km in 0.5 hours, 13,422.5 km/h. Alert.</p>
<p>And below it stands a sentence that is just as important as the alert: first check whether a VPN or a company proxy is involved. If the company sends its traffic out through a data centre in London, then everybody who switches on the VPN is &ldquo;in London&rdquo; within a second. A rule that does not know this will report the entire sales team every morning at nine.</p>
{note('Location from an IP address is a guess, not a fact. Treat impossible travel as a reason to check, then confirm with the user through a trusted channel such as a known phone number.')}
<h3>What is normal for this person</h3>
<p>The idea goes further than places. A system can learn for every user when they work, which servers they use, and how much they normally download. This is called user and entity behaviour analytics, UEBA. A clerk who opens about forty files a day and today opens four thousand has done nothing forbidden. She was allowed to open every single one of them. But it is not her day.</p>
<p>Such a system has two weaknesses, and the postwoman has them too. It knows nothing about people who moved in last week, because there is no &ldquo;as always&rdquo; yet. And whoever changes slowly, a few more files every day, takes the &ldquo;as always&rdquo; along with him.</p>
''', kw=['impossible travel', 'haversine', 'geo location', 'UEBA', 'behaviour analytics', 'baseline', 'VPN false positive', 'anomaly'])

K.lesson('baserate', 'The base rate problem: why most alerts are false', f'''
<h3>The car alarm at night</h3>
<p>Every car in the street has an alarm. One night one of them goes off. What do you do? Most people turn over and pull the blanket over their ears. They are not bad people. They have simply learned that in the last hundred cases it was a cat, a lorry or the wind.</p>
<p>Now the manufacturer comes and says: our alarm detects 99 out of 100 thefts, and it goes off by mistake only once in a hundred nights. That sounds excellent. And yet the person under the blanket is right.</p>
<p>Count it. In a town there are 10,000 cars. In one night one is broken into. The alarm on that one goes off, very probably. But on the other 9,999 it goes off by mistake once in a hundred, so on about 100 cars. In this night you hear 101 alarms, and one of them is real.</p>
<p>The alarm has not become worse. There are just so terribly many cars to which nothing happens.</p>
<h3>One million events</h3>
<p>It is the same with security alerts, only with bigger numbers.</p>
{viz('cybaserate')}
<p>One million events. 100 of them are attacks, 999,900 are normal. The detector finds 99 of the attacks. It also wrongly flags 1 percent of the normal ones, which is 9,999. On the desk of the analyst are now 10,098 alerts, and 99 of them are real. That is 0.98 percent, less than one in a hundred.</p>
<p>This share is called precision. The mistake of confusing it with the 99 percent of the detector is called the base rate fallacy. Stefan Axelsson showed in 1999 what it means for detecting intruders.</p>
<p>There are three controls, so try three things. First set the detection rate from 99 down to 50. You find only half the attacks, and the precision falls to about half as well. Then put it back and set the false alarm rate from 1 percent to 0.01 percent. Now there are 99 real ones and about 100 false ones, so every second alert is real. And at the end set the real attacks to 10,000. The same detector that was hopeless a moment ago is suddenly quite good.</p>
{run('base_rate')}
<p>The table says it all in five rows. Row 1 is our case, 0.0098. Row 2 has ten times fewer false alarms, 0.0901. Row 3 has a hundred times fewer, 0.4975. Row 4 has a hundred times more attacks, 0.5. And row 5 is the surprising one: a detector that finds only every second attack, but almost never raises a false alarm, reaches 0.3334. That is 34 times better than the &ldquo;99 percent detector&rdquo; from row 1, measured by what the analyst has on the desk.</p>
{fxs(fx('Bayes’ rule for alerts', 'P(attack | alert) = P(alert | attack) P(attack) / P(alert)', 'P(alert) = TPR &middot; P(attack) + FPR &middot; (1 &minus; P(attack)).', key=True),
     fx('Precision', 'precision = TP / (TP + FP)', '99 / (99 + 9999) &asymp; 0.0098.', key=True),
     fx('Two independent signals must agree', 'TPR = TPR<sub>1</sub> TPR<sub>2</sub>, FPR = FPR<sub>1</sub> FPR<sub>2</sub>', '0.9 &times; 0.9 = 0.81 detection, but 0.01 &times; 0.01 = 0.0001 false alarms. Precision jumps.'))}
<h3>Two signals that have to agree</h3>
<p>The third card shows the trick that is used most often in practice: only raise the alarm when two different signals agree. Each finds 90 percent and is wrong in 1 percent. Together they find 0.9 × 0.9 = 81 percent. That is a loss. But both are wrong at the same time only in 0.01 × 0.01, one in ten thousand. With our million events that makes 81 real ones and about 100 false ones. Out of 10,000 false alarms you have made 100, and paid for it with 18 attacks that were missed by this rule and which another one now has to find.</p>
<p>It only works if the two signals really are independent. Two alarms that both react to the same cat are one alarm.</p>
<p>When people see false alarms all day, they begin to close them without reading. This is called alert fatigue, and it is no weakness of character. It is the blanket over the ears.</p>
''', kw=['base rate fallacy', 'Axelsson', 'Bayes rule', 'precision', 'false positive rate', 'true positive rate', 'alert fatigue', 'risk based alerting'])

K.lesson('integrity', 'Keeping logs trustworthy: time, retention and tamper evidence', f'''
<h3>Three questions to a book</h3>
<p>The harbour master has a book in which every ship is entered. Today there is a dispute: was the Aurora in the harbour on the evening of the third or not? The book is brought in. And before anybody reads the entry, three questions are asked. Was the clock right? Does the book go back that far? And is this still the page that was written that evening?</p>
<p>A log has to stand up to the same three questions.</p>
<h3>The clock, the length and the page</h3>
<p>The clock. One server is five minutes slow. In its log the intruder comes in at 10:02, in the log of the next server he leaves at 10:00. The story runs backwards. That is why all machines get their time from the same source with NTP, and that is why logs are written in UTC, with the time zone next to it.</p>
<p>The length. Many break-ins are only noticed after months. Anyone who keeps logs for seven days then opens the book and finds the last week. The payment card standard PCI DSS asks for at least one year, with the last three months ready to hand. The Indian authority CERT-In asks for 180 days.</p>
<p>The page. An intruder with administrator rights can delete the log. The first answer is simple: every line leaves the machine at the moment it is written and goes to a store that only accepts new lines. He can then burn the book, but the copy has long been in the next town.</p>
<h3>The scarf that holds on to itself</h3>
<p>The second answer is a neat piece of craft. Knit a scarf in which every row holds on to the row below it. You cannot take out row 3 and leave the others as they are. Everything above it comes undone.</p>
{viz('cyhashchain')}
<p>Every line gets a hash, and into this hash goes not only the text of the line but also the hash of the line before. Play it first with nothing changed: five lines are checked, five times the recalculated value matches the stored one. Then choose the edit. In line 3 it now says &ldquo;exported 9 rows&rdquo;. The check breaks at line 3. Then the delete: line 4 is gone, and the line after it no longer fits its predecessor.</p>
{run('hash_chain')}
<p>The program confirms it in three rows. Untouched: <code>None</code>, no broken line. Line 3 edited: broken at 3. Line 4 deleted: broken at 4.</p>
{fxs(fx('Hash chain', 't<sub>i</sub> = HMAC<sub>K</sub>(t<sub>i&minus;1</sub> || m<sub>i</sub>), t<sub>0</sub> = start value', 'Changing m<sub>j</sub> changes t<sub>j</sub>, so the check fails at record j.', key=True),
     fx('Cost to check', 'n records need n HMAC computations', 'A million records take well under a second on a laptop.'))}
<h3>Why a key is needed</h3>
<p>There is one thing you have to think of. If only a normal hash were used, the intruder could change line 3 and then simply recalculate all the lines after it. The scarf would be complete again, just with a different row in it. That is why the program uses an HMAC, a hash with a secret key, and the key is on another machine. Without the key he cannot knit.</p>
{note('A hash chain shows that a log was changed, not what it said before. Pair it with copies kept on a separate system that the attacker cannot reach.')}
<p>One gap remains, and you should know it. If somebody cuts off the end of the log, the last ten lines, then the rest is a flawless chain. Nothing in it says that it used to be longer. That is why the number of lines and the last hash are sent to somewhere else at regular intervals.</p>
''', kw=['log integrity', 'NTP', 'UTC', 'retention', 'PCI DSS requirement 10', 'write once storage', 'WORM', 'hash chain', 'HMAC', 'Schneier and Kelsey', 'secure audit log', 'journal sealing', 'Certificate Transparency'])

K.lesson('soc', 'The security operations centre: people, triage and automation', f'''
<h3>The nurse at the entrance</h3>
<p>In an emergency department a nurse sits at the entrance. She does not cure anyone. She looks at each person for two minutes and decides: straight away, soon, or please take a seat. If she did not do that, the man with the splinter would be treated before the woman with the heart attack, because he arrived earlier.</p>
<p>The room in which people work with the SIEM is called a security operations centre, or SOC. It is often built up like that hospital. The first line looks at every new alert and sorts. The second line takes on the real cases and digs deeper. The third line has no waiting room at all. These people go looking for intruders that no rule has reported yet, and when they find something, they write a new rule out of it. This is called threat hunting.</p>
{steps('Triage of one alert, the way a tier 1 analyst does it', [
    'Read the alert: which rule fired, on which host and user, and when.',
    'Check the context: is the host important, does the user have admin rights, is the IP known good or known bad.',
    'Look at nearby events from the same user, host and IP in the minutes before and after.',
    'Decide: false alarm (close it with a reason), or real or unsure (raise to tier 2 with notes).',
    'If it was a false alarm, suggest a rule change so it does not happen again.'])}
<p>The fifth step is the one that is dropped first when things are busy, and the one that decides whether things will still be busy next year. Whoever closes the same false alarm forty times has not worked forty times. He has not worked thirty nine times.</p>
{fxs(fx('Mean time to detect', 'MTTD = (&Sigma; detection time &minus; start time) / number of incidents', 'Incidents found after 2, 5, 11 and 30 days give MTTD = 12 days.', key=True),
     fx('Analysts needed', 'analysts = alerts per day &times; minutes per alert / minutes per shift', '3000 alerts of 10 minutes over 480 minute shifts need 62.5 analysts. Cutting false alarms is cheaper.'))}
<h3>How long, and how many people</h3>
<p>The first card is about how long an intruder stays unnoticed on average, the mean time to detect. Four cases, found after 2, 5, 11 and 30 days. Together 48, divided by 4 makes 12 days. Notice how much the one case with 30 days pulls. Without it the average would be 6.</p>
<p>The second card is about people. 3,000 alerts a day, 10 minutes each, makes 30,000 minutes. One person has 480 minutes in a shift. That is 62.5 people, for nothing but looking at alerts. No company hires them. What happens instead: 10 minutes become 40 seconds, and we are back under the blanket. If you improve the rules so that only 300 alerts remain, you need 6.25 people who really have ten minutes each.</p>
<h3>What a machine can take over</h3>
<p>Some of the ten minutes can be done by a machine. A SOAR tool works through a fixed list: look up the address, check whether the user is on a business trip, open a ticket, lock the account if everything points the same way, and then ask a human. Leave the last step in. A machine that locks accounts by itself is also a machine with which a stranger can lock the accounts of the whole board of directors, simply by typing wrong passwords.</p>
''', kw=['SOC', 'security operations centre', 'tier 1', 'tier 2', 'threat hunting', 'MTTD', 'MTTR', 'triage', 'SOAR', 'playbook', 'detection engineering'])

K.lesson('versus', 'SIEM compared with other monitoring tools', f'''
<h3>The caretaker, the camera and the woman on the second floor</h3>
<p>In a block of flats there is a caretaker, a camera at the entrance, a smoke alarm in every flat and a woman on the second floor who knows everyone. All four &ldquo;watch&rdquo;. Nobody would think of getting rid of the smoke alarms because there is a camera.</p>
<p>With the security tools the names are so similar that people do ask this question.</p>
{versus('Which monitoring tool does what', ['', 'Log management', 'SIEM', 'EDR', 'XDR', 'SOAR'], [
    ['Main job', 'Collect, store and search logs', 'Correlate all sources and alert', 'Watch and control each endpoint', 'Unify several sensors from one vendor', 'Automate response steps'],
    ['Sees', 'Whatever is sent to it', 'Every log source', 'Processes, files and memory on one host', 'Endpoint, email, network, cloud', 'Alerts from other tools'],
    ['Can act', 'No', 'Alerts only, actions through SOAR', 'Yes: kill process, isolate host', 'Yes, within its products', 'Yes: lock accounts, block IPs, open tickets'],
    ['Weak spot', 'No detection logic', 'Only as good as its rules and data', 'Blind where no agent runs', 'Ties you to one vendor', 'A bad playbook acts fast and wrong']],
    'Use EDR on every machine for depth, a SIEM for the whole picture and for evidence, and SOAR to take the boring steps off analysts.')}
<p>Read the row &ldquo;Sees&rdquo; from left to right. EDR is the smoke alarm in the flat: it knows exactly what goes on in this one machine, and nothing about the one next door on which nobody installed it. The SIEM is the woman on the second floor. She sees nothing in detail, but she gets to hear everything, and she is the only one who notices that the same stranger rang at three doors. SOAR is the caretaker who actually goes and turns off the water.</p>
<p>And read the row &ldquo;Weak spot&rdquo;. The one for SOAR says that a bad list works fast and wrong. A caretaker who turns off the water to the wrong house at three in the morning was also quick.</p>
<p>For a small company the order is usually this: first EDR on every machine, because it also acts. Then the logs of the login service, the mail and the cloud in one place. The big SIEM with all its sources comes when somebody is there to read it.</p>
''', kw=['comparison', 'log management', 'SIEM', 'EDR', 'NDR', 'XDR', 'SOAR'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The dog that barks</h3>
<p>A child notices that the dog is barking differently from usual. A dog owner knows what it means. A trainer can teach a dog to bark only at strangers and to be quiet when the postman comes. The last one is the hard part, and it is the same with rules.</p>
{ladder(
    '<p>Every computer keeps a diary called a log. If a stranger tries many wrong passwords, the diary shows it, and a guard program can raise an alarm.</p>',
    '<p>Log sources and Windows event IDs, syslog, parsing with regular expressions, sliding window and correlation rules, impossible travel with haversine, Bayes and the base rate problem, hash chained logs.</p>',
    '<p>Run a SIEM, write and test Sigma rules mapped to MITRE ATT&amp;CK, measure precision and coverage, build SOAR playbooks, and size storage and retention for laws such as PCI DSS and CERT-In.</p>',
    '<p>Streaming detection at scale, graph based correlation of attack stories, learning baselines that stay robust when attackers poison them, provable log integrity with forward secure keys, and cost aware alert ranking.</p>')}
{grow('Explain what a log and a SIEM are, and why alerts need people.',
      'Parse logs, write detection rules and work out their precision.',
      'Design and tune a detection programme for a whole company.')}
<p>If you want to begin today, you need no SIEM. On a Linux machine type <code>journalctl</code> and look for &ldquo;Failed password&rdquo;. On Windows open the Event Viewer and look for 4625. Your own two typos from last week are probably in there, with the exact second.</p>
''', kw=['beginner', 'expert', 'detection programme', 'forward secure logging'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the boat hire in Paraty</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Paraty, on the coast of Brazil, Luzia and her brother Davi run a boat hire with a booking page. Eleven boats, two offices, a server that a cousin set up once. In March customers write that they have received a strange message about their booking. Luzia asks her cousin to look in the logs. He opens them and says: &ldquo;They go back four days.&rdquo;</p>
<p>They begin again from the start. First the question of what they want to know on a bad day. Luzia writes it on the back of a tide table: who logged in to the booking system, from where, who downloaded the customer list, who created a new user. Four questions, so four sources. The lines from the coffee machine, which for some reason has a network connection, are not among them.</p>
<p>A free SIEM runs on a small rented machine that has a different password from everything else. The first evening is disappointing. The booking page writes the time in Brazilian time, the server in UTC. A login from 21:00 appears three hours before the click that caused it. Davi sets everything to UTC and pins a note to the wall: minus three.</p>
<p>The first rule is copied from the internet: alert at three failed logins. On Saturday there are 26 alerts. All of them are Seu Antônio from the jetty, who types with wet fingers. Luzia wants to switch the thing off. Davi counts instead. On normal days nobody but Antônio gets beyond four mistakes in ten minutes. So: eight failures in ten minutes, and in addition anything from outside Brazil. The next Saturday there are none.</p>
<p>Then a message on a Wednesday at 02:40. One address has tried eleven different user names, one time each. With the first rule nobody would have seen it, because no user had more than one failure. Davi had added a second one that counts how many different names an address tries. The twelfth name was <code>teste</code>, an account from the time when the page was built. It worked.</p>
<p>Luzia reads the lines aloud, one after another. 02:40, <code>teste</code> logged in. 02:41, the customer list was opened. 02:41, the customer list was opened again. She locks the account from her bed. It took nine minutes from the first line to the last.</p>
<p>Afterwards they look at the store with the copies. On the server itself the log of that night is gone. Somebody had cleaned up. The lines on the rented machine are all there, in order, and the check runs through without a break. Luzia prints out the page and hangs it next to the note with minus three.</p>
<p>&ldquo;Without that,&rdquo; says Davi, &ldquo;we would have written to our customers again that we do not know.&rdquo;</p>
<h3>A wrong belief: &ldquo;We collect everything, so we are safe&rdquo;</h3>
<p>A cellar full of unread diaries protects nobody. Target had the alerts. What was missing was a person whose job it was to get up from the chair.</p>
<p>It is even worse than useless. Whoever collects everything pays for it, and has less money left for the person. Whoever collects everything raises more alarms, and the real one lies among ten thousand. Four sources with ten good rules and somebody who reads them beat forty sources without anyone.</p>
<p>A good test is this: for every source, name one question that it answers on a bad day. If you cannot think of one, it is the film of the cat.</p>
<h3>What you should take with you</h3>
<ul><li>One line is dull. Two lines from two systems tell the story. For this they have to have the same form.</li><li>A rule either matches, counts in a window, or joins two events. The success after the failures is the one that counts.</li><li>With rare attacks almost every alarm is false. Cutting false alarms helps more than finding a little more.</li><li>Unusual for this person says more than forbidden.</li><li>Right clock, long enough, and a copy where the intruder cannot reach it.</li><li>Silence can also mean that the parser is broken.</li></ul>
<p>Something for today: open the login history of your mail account. Almost every provider shows it, with place, device and time. Go through the lines and say to each one &ldquo;that was me, there&rdquo;. The one where you hesitate is exactly the line for which all of this was invented.</p>
{recap([
    '<b>Logs and SIEM</b>: logs are each system’s diary. A SIEM collects, normalises, stores and checks them with rules (term from Gartner, 2005). Target 2013 and Equifax 2017 show logs must be watched and tools kept working.',
    '<b>Sources</b>: identity, endpoint, network, cloud and apps. Windows 4624, 4625, 4672, 4688, 4720, 1102. Syslog RFC 5424. NTP time, never log secrets.',
    '<b>Parsing</b>: regular expressions turn text into fields in one schema (ECS, CIM, OCSF). Enrich with geo, threat intel and asset value. Keep the raw line.',
    '<b>Rules</b>: match, threshold in a sliding window, correlation (failures then success). Sigma rules as data, mapped to ATT&amp;CK T1110, T1078, T1070.',
    '<b>Baselines</b>: impossible travel with haversine and v = d / t, UEBA. Check VPNs before alerting.',
    '<b>Base rate</b>: precision = TP / (TP + FP). Rare attacks make most alerts false (Axelsson 1999). Cut false alarms, combine signals.',
    '<b>Trust</b>: UTC and NTP, retention (PCI 1 year, CERT-In 180 days), ship logs off the host, HMAC hash chains (Schneier and Kelsey 1998).'],
    'Security Operations 1.2: incident response, from the first alert to the lessons learned.')}
{files('Three tasks: parse an SSH log line, a sliding window brute force rule, and finding the first broken link in a hash chained log.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is a SIEM mainly used for?', ['Writing code', 'Collecting logs from many systems and alerting on suspicious patterns', 'Encrypting disks', 'Blocking spam only'], 1, 'Collect and alert.', 'It puts all logs in one shape and runs detection rules on them.')
K.quiz('e', 'Which Windows event ID means a failed logon?', ['4624', '4688', '4625', '1102'], 2, 'Failed.', '4624 is a successful logon, 4688 a new process, 1102 the log being cleared.')
K.quiz('e', 'Why must every server’s clock be synced with NTP?', ['To save power', 'So events from different machines can be put in the right order', 'To speed up logins', 'NTP encrypts logs'], 1, 'Order.', 'Wrong clocks scramble the story of an attack.')
K.quiz('e', 'Which of these should never be written to a log?', ['A user name', 'A failed login time', 'A user’s password', 'The source IP'], 2, 'Secrets.', 'Logs are read by many people and kept for a long time.')
K.quiz('m', 'Many failed logins from one IP, then a success from the same IP. Why is this worse than the failures alone?', ['It is not worse', 'The attacker may have guessed the password and is now inside', 'It means the firewall is off', 'It shows a disk fault'], 1, 'Correlation.', 'ATT&amp;CK calls using a guessed or stolen login T1078, Valid Accounts.')
K.quiz('m', 'An attacker tries one common password on 500 different accounts. Which rule catches it best?', ['Failures per account in 5 minutes', 'Distinct accounts failed per source IP', 'Successful logins per day', 'Disk usage'], 1, 'Spraying.', 'Each account sees only one failure, so per account counts miss it.')
K.quiz('m', 'What is Sigma?', ['A SIEM product', 'A shared format for writing detection rules as data that converts to any SIEM', 'An encryption mode', 'A Windows event'], 1, 'Rules as data.', 'Started by Florian Roth and Thomas Patzke in 2017.')
K.quiz('m', 'Why should logs be sent off the machine quickly?', ['To free disk space only', 'An attacker with admin rights can delete local logs', 'Local logs are always wrong', 'It is faster to read them'], 1, 'Hide tracks.', 'Clearing logs is ATT&amp;CK technique T1070.')
K.quiz('m', 'Logins from Mumbai and then London 30 minutes apart. What is a likely honest explanation to rule out first?', ['A slow clock', 'A VPN or proxy that makes the user appear elsewhere', 'A full disk', 'An old browser'], 1, 'VPN.', 'IP location is a guess, so check known VPN ranges.')
K.quiz('h', 'A detector has 99% detection and 1% false alarms. Attacks are 1 in 10000 events. About what share of alerts are real?', ['99%', '50%', 'About 1%', '0%'], 2, 'Base rate.', 'Precision is about 0.0098, as Axelsson showed in 1999.')
K.quiz('h', 'To improve precision when attacks are rare, which change helps most?', ['Raise detection from 99% to 99.5%', 'Cut the false alarm rate from 1% to 0.01%', 'Add more storage', 'Use a bigger screen'], 1, 'False alarms.', 'The number of false alarms scales with the huge number of normal events.')
K.quiz('h', 'In a hash chained log, an intruder deletes record 4 of 10. Where does the checker first fail?', ['Record 1', 'At the record that now sits where record 4 was', 'Record 10 only', 'It never fails'], 1, 'Next link.', 'The old record 5 now follows record 3, and its tag does not match.')
K.quiz('h', 'Why is an HMAC with a key kept elsewhere better than a plain hash for a tamper evident log?', ['It is shorter', 'Without the key, an intruder cannot recompute valid tags after changing records', 'It is faster', 'It compresses the log'], 1, 'Key.', 'With a plain hash, an intruder can rebuild the whole chain.')
K.quiz('x', 'In the style of a CMU security operations exam: normal users average 2 failed logins per window (Poisson). With N = 5, about what share of user windows trip the rule?', ['0.5%', 'About 5.3%', '50%', '20%'], 1, '1 &minus; P(X &le; 4).', 'e<sup>&minus;2</sup>(1 + 2 + 2 + 4/3 + 2/3) &asymp; 0.947, so about 0.053.')
K.quiz('x', 'In the style of an MIT 6.858 question: two independent detectors must both alert. Each has TPR 0.9 and FPR 0.01. What are the combined rates?', ['TPR 0.9, FPR 0.01', 'TPR 0.81, FPR 0.0001', 'TPR 0.99, FPR 0.02', 'TPR 0.81, FPR 0.02'], 1, 'Multiply.', 'Both must fire, so both rates multiply. Detection drops a little, false alarms drop a hundred times.')

K.calc('e', 'Failures from one IP at minutes 10, 11, 11, 12, 12 and 13. At minute 13 with a 5 minute window, how many are counted?', '6', 'Count those after minute 8.', ['The window covers 8 &lt; t &le; 13.', 'All six failures are inside.', eq('count = 6')], check=6)
K.calc('e', '2000 events per second. How many events per day?', '172800000', 'Seconds in a day.', ['A day has 24 &times; 3600 = 86400 seconds.', '2000 &times; 86400.', eq('172800000 events')], check=2000 * 86400)
K.calc('e', '99 true alerts and 9999 false alarms. What is the precision? Round to 4 decimals.', '0.0098', 'TP / (TP + FP).', ['TP + FP = 10098.', '99 / 10098.', eq('0.0098')], check=round(99 / 10098, 4))
K.calc('m', '172.8 million events a day at 500 bytes each. How many GB a day? (1 GB = 10<sup>9</sup> bytes)', '86.4', 'Multiply then divide.', ['172800000 &times; 500 = 86400000000 bytes.', 'Divide by 10<sup>9</sup>.', eq('86.4 GB per day')], check=86.4)
K.calc('m', 'Keep 86.4 GB a day for 180 days, as CERT-In asks. How many GB?', '15552', 'Multiply.', ['86.4 &times; 180.', 'Before any compression.', eq('15552 GB, about 15.6 TB')], check=round(86.4 * 180, 6))
K.calc('m', 'Base rate 1 in 10000, detection 0.99, false alarm rate 0.01. P(attack | alert)? Round to 4 decimals.', '0.0098', 'Bayes.', ['Top: 0.99 &times; 0.0001 = 0.000099.', 'Bottom: 0.000099 + 0.01 &times; 0.9999 = 0.010098.', eq('0.000099 / 0.010098 &asymp; 0.0098')], check=round(0.99e-4 / (0.99e-4 + 0.01 * 0.9999), 4))
K.calc('m', 'A user logs in 5000 km away 2.5 hours after the last login. Speed in km per hour?', '2000', 'Distance over time.', ['v = d / &Delta;t.', '5000 / 2.5.', eq('2000 km/h, faster than a jet, so alert')], check=2000)
K.calc('m', 'Two places on the equator are 10 degrees of longitude apart. Distance in km with R = 6371? Round to 2 decimals.', '1111.95', 'Arc length.', ['On the equator d = R &times; &Delta;&lambda; in radians.', '10 degrees = &pi;/18 = 0.174533 radians.', eq('6371 &times; 0.174533 &asymp; 1111.95 km')], check=round(6371 * math.pi / 18, 2))
K.calc('m', 'Incidents were found 2, 5, 11 and 30 days after they started. What is the MTTD in days?', '12', 'Average.', ['Sum = 48.', 'There are 4 incidents.', eq('48 / 4 = 12 days')], check=12)
K.calc('h', '3000 alerts a day, 10 minutes each, 480 minute shifts. How many analysts?', '62.5', 'Total minutes over shift.', ['3000 &times; 10 = 30000 minutes.', 'Divide by 480.', eq('62.5 analysts')], check=62.5)
K.calc('h', '100 attacks in 1000000 events and perfect detection. What false alarm rate gives precision 0.5? Round to 6 decimals.', '0.0001', 'FP must equal TP.', ['TP = 100, so FP must be 100.', 'FPR = 100 / 999900.', eq('&asymp; 0.0001, that is 0.01%')], check=round(100 / 999900, 6))
K.calc('h', '100000000 normal events a day and a false alarm rate of 0.001%. How many false alarms a day?', '1000', 'Rate as a fraction.', ['0.001% = 0.00001.', '10<sup>8</sup> &times; 10<sup>&minus;5</sup>.', eq('1000 false alarms')], check=1000)
K.calc('x', 'Two detectors must both fire: TPR 0.81, FPR 0.0001. 100 attacks in 1000000 events. Precision? Round to 4 decimals.', '0.4475', 'TP / (TP + FP).', ['TP = 100 &times; 0.81 = 81.', 'FP = 999900 &times; 0.0001 = 99.99.', eq('81 / 180.99 &asymp; 0.4475')], check=round(81 / (81 + 99.99), 4))
K.calc('x', 'Normal failures per window follow Poisson with &lambda; = 2. P(X &ge; 5)? Round to 4 decimals.', '0.0527', '1 minus P(0 to 4).', ['P(X &le; 4) = e<sup>&minus;2</sup>(1 + 2 + 2 + 4/3 + 2/3) = 7e<sup>&minus;2</sup>.', '7 &times; 0.135335 = 0.947347.', eq('1 &minus; 0.947347 &asymp; 0.0527')], check=round(1 - 7 * math.exp(-2), 4))

K.assign('parse_ssh', 'e', 'Parse an SSH log line',
         '<p>Write <code>parse_ssh(line)</code>. If the line contains <code>Failed password for USER from IP</code> or <code>Accepted password for USER from IP</code>, return a tuple <code>(user, ip, outcome)</code> where outcome is "failure" or "success". Otherwise return None.</p>',
         '''
import re

def parse_ssh(line):
    # your code here
    pass
''', [('parse_ssh("Nov 15 09:12:04 web1 sshd[811]: Failed password for root from 203.0.113.9 port 52144 ssh2")', ('root', '203.0.113.9', 'failure')),
      ('parse_ssh("Nov 15 09:14:40 web1 sshd[815]: Accepted password for deploy from 10.0.0.5 port 50001 ssh2")', ('deploy', '10.0.0.5', 'success')),
      ('parse_ssh("Nov 15 09:20:00 web1 cron[90]: job started")', None)],
         '''
import re

def parse_ssh(line):
    match = re.search(r"(Failed|Accepted) password for (\\S+) from (\\S+)", line)
    if match is None:
        return None
    word, user, ip = match.groups()
    outcome = "failure" if word == "Failed" else "success"
    return (user, ip, outcome)
''', 'One regular expression with three groups: the word, the user and the IP.', '<p>Real SSH logs also have lines such as "Invalid user" and "Disconnected", so real parsers carry several patterns.</p>')
K.assign('window_alerts', 'm', 'A sliding window brute force rule',
         '<p>events is a list of <code>(minute, ip)</code> failures in time order. Write <code>window_alerts(events, n, w)</code> that returns the list of IPs, in the order they first alert, that have at least n failures with minutes in the range <code>minute &minus; w &lt; t &le; minute</code> at the moment of a failure. Each IP alerts at most once.</p>',
         '''
def window_alerts(events, n, w):
    # your code here
    pass
''', [('window_alerts([(10, "C"), (11, "C"), (11, "C"), (12, "C"), (12, "C")], 5, 5)', ['C']),
      ('window_alerts([(1, "B"), (7, "B"), (13, "B"), (19, "B"), (25, "B")], 5, 5)', []),
      ('window_alerts([(1, "B"), (7, "B"), (13, "B"), (19, "B"), (25, "B")], 5, 60)', ['B']),
      ('window_alerts([(1, "A"), (2, "B"), (2, "A"), (3, "B"), (3, "A")], 3, 5)', ['A'])],
         '''
def window_alerts(events, n, w):
    alerted = []
    for minute, ip in events:
        if ip in alerted:
            continue
        count = 0
        for t, other_ip in events:
            if other_ip == ip and minute - w < t <= minute:
                count += 1
        if count >= n:
            alerted.append(ip)
    return alerted
''', 'For each failure, count earlier and same time failures from the same IP that fall in the window.', '<p>This simple version looks back over the whole list each time. A real SIEM keeps a queue per IP, as in the brute_rule program, so each event costs almost nothing.</p>')
K.assign('first_broken', 'h', 'Find the tampered line in a hash chained log',
         '<p>Each record is <code>[text, tag]</code>, where tag is the first 12 hex digits of SHA-256 of <code>previous_tag + "|" + text</code> and the first previous tag is <code>"start"</code>. Write <code>first_broken(records)</code> that returns the line number (from 1) of the first record whose tag does not match, or None if all match. Use the stored tag as the previous tag for the next record.</p>',
         '''
import hashlib

def make_tag(prev, text):
    return hashlib.sha256((prev + "|" + text).encode()).hexdigest()[:12]

def first_broken(records):
    # your code here
    pass
''', [('first_broken([["a", make_tag("start", "a")], ["b", make_tag(make_tag("start", "a"), "b")]])', None),
      ('first_broken([["a", make_tag("start", "a")], ["B", make_tag(make_tag("start", "a"), "b")]])', 2),
      ('first_broken([["x", "000000000000"]])', 1),
      ('first_broken([])', None)],
         '''
import hashlib

def make_tag(prev, text):
    return hashlib.sha256((prev + "|" + text).encode()).hexdigest()[:12]

def first_broken(records):
    prev = "start"
    number = 1
    for text, stored in records:
        if make_tag(prev, text) != stored:
            return number
        prev = stored
        number += 1
    return None
''', 'Walk the records, recompute each tag from the previous stored tag and the text, and stop at the first mismatch.', '<p>Real systems use an HMAC with a secret key, so an intruder cannot simply recompute all the tags after a change.</p>')

K.must('SIEM', 'Collects, normalises, stores and checks logs from every source (Gartner 2005). Target 2013 alerts ignored, Equifax 2017 expired certificate: logs must be watched and tools maintained.')
K.must('Log sources', 'Identity, endpoint, network, cloud, apps. Windows 4624 ok, 4625 fail, 4672 admin, 4688 process, 4720 new user, 1102 log cleared. Syslog RFC 5424. NTP and UTC. Never log secrets.')
K.must('Rules', 'Match, threshold in a sliding window, correlation (fails then success). Spraying: distinct accounts per IP. Sigma (2017) rules as data mapped to ATT&amp;CK T1110, T1078, T1070.')
K.must('Impossible travel', 'Haversine d = 2R arcsin &radic;(sin<sup>2</sup>(&Delta;&phi;/2) + cos &phi;<sub>1</sub> cos &phi;<sub>2</sub> sin<sup>2</sup>(&Delta;&lambda;/2)), R = 6371 km, v = d / t over 900 km/h. Rule out VPNs. UEBA baselines.')
K.must('Base rate', 'P(attack | alert) = TPR p / (TPR p + FPR (1 &minus; p)). Precision = TP / (TP + FP). Rare attacks make most alerts false (Axelsson 1999). Cut FPR, combine signals. Alert fatigue.')
K.must('Log trust', 'UTC with NTP, retention (PCI DSS 1 year with 3 months online, CERT-In 180 days and 6 hour reporting), forward off host, WORM storage, HMAC hash chain t<sub>i</sub> = HMAC(t<sub>i&minus;1</sub> || m<sub>i</sub>).')
K.must('SOC', 'Tier 1 triage, tier 2 investigation, tier 3 hunting and rules. MTTD and MTTR. SOAR playbooks automate lookups and containment. Detection engineering: rules as tested code.')

T = K.topic(
    slug='cy-siem', topic='cy-siem', step=(1, 'Detect, respond and investigate', 'cy-o1', 'How defenders watch logs and raise alerts, handle an incident step by step, and collect digital evidence that holds up.', 'Intermediate'),
    title='Logging, monitoring and the SIEM', short='Logging and SIEM', badge='1.1', minutes=80,
    lead='How defenders see attacks: which logs to collect, how a SIEM parses them into one shape, how detection rules with time windows and correlation work, impossible travel with the haversine formula, why most alerts are false when attacks are rare, and how to keep logs trustworthy with time sync, retention and hash chains.',
    desc='logging, SIEM, security information and event management, log sources, Windows event ID 4624 4625 4688 1102, syslog, RFC 5424, parsing, normalisation, schema, OCSF, enrichment, detection rule, threshold, sliding window, correlation, brute force, password spraying, Sigma, MITRE ATT&CK, impossible travel, haversine, UEBA, base rate fallacy, Bayes, precision, alert fatigue, log integrity, hash chain, HMAC, retention, PCI DSS, CERT-In, SOC, MTTD, MTTR, SOAR, EDR, XDR',
    summary='Log sources, parsing, detection rules, impossible travel, the base rate problem, tamper evident logs and the SOC.',
    keywords=['SIEM', 'logs', 'Windows events', 'syslog', 'detection rules', 'Sigma', 'impossible travel', 'base rate', 'hash chain', 'SOC'],
    recap='<p>Collect the right logs with the right time, put them in one shape, write rules that tell a story, measure how many alerts are real, and protect the logs themselves.</p>',
    added='2026-11-15')
