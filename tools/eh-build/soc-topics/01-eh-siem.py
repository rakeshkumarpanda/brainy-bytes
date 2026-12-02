# SOC 1.1: SIEM and log management. Checked against NIST SP 800-92 (log management), the Wazuh documentation
# (agents, manager, indexer and dashboard, rule levels 0 to 15, custom rules in local_rules.xml with IDs from 100000,
# frequency and timeframe options, same_srcip, built in SSH rule 5716 for authentication failures, file integrity
# monitoring and security configuration assessment), the Elastic Common Schema and Elastic Agent with Fleet, the
# elastic/detection-rules project, Microsoft Sentinel and KQL (SigninLogs), Splunk SPL basics, Bloomberg
# Businessweek's 2014 reporting that Target's FireEye system raised alerts in November 2013 that were not acted on,
# and the US House Oversight Committee report (December 2018) that Equifax missed the 2017 data theft partly because a
# traffic inspection certificate had expired 19 months earlier. Base rate figures are worked examples.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-siem')
K = Kit()

K.code('normalise', r'''
# Three log formats, one common shape: the first job of every SIEM (made up lines, ECS style field names)
import json, re

linux = "Dec  2 09:00:05 web1 sshd[811]: Failed password for root from 203.0.113.7 port 50122 ssh2"
windows = json.dumps({"EventID": 4625, "TargetUserName": "admin", "IpAddress": "203.0.113.7", "Computer": "PC-12"})
firewall = "2026-12-02T09:00:07Z,deny,203.0.113.7,10.0.0.5,3389"

def from_linux(line):
    m = re.search(r"(\S+) sshd\[\d+\]: Failed password for (\S+) from (\S+)", line)
    return {"host.name": m[1], "user.name": m[2], "source.ip": m[3], "event.outcome": "failure"}

def from_windows(text):
    e = json.loads(text)
    return {"host.name": e["Computer"], "user.name": e["TargetUserName"], "source.ip": e["IpAddress"],
            "event.outcome": "failure" if e["EventID"] == 4625 else "success"}

def from_firewall(line):
    ts, action, src, dst, port = line.split(",")
    return {"source.ip": src, "destination.ip": dst, "destination.port": int(port), "event.outcome": action}

for rec in (from_linux(linux), from_windows(windows), from_firewall(firewall)):
    print(rec)
print("Now one search for source.ip 203.0.113.7 finds all three.")
''')

K.code('correlate', r'''
# A correlation rule: several failures and then a success from the same address within 10 minutes (made up events)
events = [(0, "203.0.113.7", "fail"), (1, "203.0.113.7", "fail"), (2, "203.0.113.7", "fail"), (3, "198.51.100.20", "fail"),
          (4, "203.0.113.7", "fail"), (5, "203.0.113.7", "fail"), (6, "198.51.100.20", "success"), (8, "203.0.113.7", "success")]
N, WINDOW = 5, 10          # minutes
fails = {}
for t, ip, outcome in events:
    recent = [x for x in fails.get(ip, []) if t - x <= WINDOW]
    if outcome == "fail":
        fails[ip] = recent + [t]
    elif len(recent) >= N:
        print(f"minute {t}: ALERT {ip} succeeded after {len(recent)} failures in {WINDOW} minutes")
    else:
        print(f"minute {t}: {ip} success, earlier failures in window: {len(recent)}, normal")
''')

K.code('travel', r'''
# Impossible travel: two sign ins for one user, too far apart for the time between them (made up sign ins)
import math

def km(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))

signins = [("asha", "09:00", (12.97, 77.59), "Bengaluru"), ("asha", "10:30", (51.51, -0.13), "London")]
(u, t1, p1, c1), (_, t2, p2, c2) = signins
hours = (int(t2[:2]) * 60 + int(t2[3:]) - int(t1[:2]) * 60 - int(t1[3:])) / 60
d = km(p1, p2)
speed = d / hours
print(f"{u}: {c1} -> {c2}, {d:,.0f} km in {hours} h = {speed:,.0f} km/h")
print("ALERT impossible travel (faster than a plane, about 900 km/h)" if speed > 900 else "possible")
print("Check for a VPN or a cloud proxy first, they cause many false alarms.")
''')

K.code('base_rate', r'''
# Why a "99% accurate" rule can still mostly raise false alarms: the base rate (worked example)
events = 1_000_000           # sign ins per day
bad_rate = 1 / 10_000        # 1 in 10,000 is really an attack
detect = 0.99                # the rule catches 99% of attacks
false_pos = 0.01             # and wrongly flags 1% of normal sign ins

bad = events * bad_rate
true_alerts = bad * detect
false_alerts = (events - bad) * false_pos
precision = true_alerts / (true_alerts + false_alerts)
print(f"real attacks: {bad:.0f}, caught: {true_alerts:.0f}")
print(f"false alarms: {false_alerts:,.0f}")
print(f"share of alerts that are real: {precision:.2%}")
print("Fix it with more context (device, location, MFA result), not by asking analysts to work faster.")
''')

K.code('retention', r'''
# How much log storage do we need? (made up daily volumes)
daily_gb = {"EDR": 40, "firewall": 25, "identity": 6, "DNS": 18, "cloud audit": 4, "email": 3}
hot_days, total_days = 30, 365
per_day = sum(daily_gb.values())
print(f"per day: {per_day} GB")
print(f"hot (fast search) for {hot_days} days: {per_day * hot_days:,} GB")
print(f"total kept for {total_days} days: {per_day * total_days:,} GB")
print("Keep identity, EDR and cloud audit longest. Many intrusions are found weeks or months later.")
''')

WAZUH = '''<!-- /var/ossec/etc/rules/local_rules.xml on the Wazuh server -->
<group name="local,sshd,">
  <rule id="100100" level="10" frequency="5" timeframe="600">
    <if_matched_sid>5716</if_matched_sid>
    <same_srcip />
    <description>Five or more failed SSH sign ins from one address in 10 minutes</description>
    <mitre>
      <id>T1110</id>
    </mitre>
  </rule>
</group>'''

KQL = '''// Microsoft Sentinel (KQL): addresses with 5 or more failed sign ins in any 10 minute window
SigninLogs
| where ResultType != "0"
| summarize Failures = count(), Users = dcount(UserPrincipalName) by IPAddress, bin(TimeGenerated, 10m)
| where Failures >= 5
| order by Failures desc'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why a SOC needs a SIEM, and why alerts alone are not enough', f'''
{talk('A security operations centre, or SOC, is the team that watches for attacks and responds to them. Its main tool is a SIEM, short for security information and event management. A SIEM collects logs from computers, servers, firewalls, cloud services and security tools, puts them in one place with one format, runs detection rules across all of them, and raises alerts for people to check. Two well known stories show that tools are not enough on their own. In late 2013 Target’s malware detection system raised alerts about the intruders who later stole about 40 million card numbers, but the alerts were not acted on in time. And in 2017 Equifax missed months of data theft partly because a certificate on a traffic inspection device had expired 19 months earlier, so that device could not see inside the traffic. When the certificate was renewed, the suspicious traffic was spotted almost at once. A SIEM is only as good as the logs it receives, the rules it runs and the people who act on its alerts.')}
{risk('Without central logging, attacks go unseen, investigations have no evidence, and intruders can delete local logs. With a badly tuned SIEM, real alerts drown in noise, which is called alert fatigue.')}
{wwh('A SIEM collects, normalises, correlates and stores security logs, and raises alerts for analysts.',
     'Attacks leave traces across many systems, and only a central view can connect them and keep the evidence safe.',
     'Collect the most valuable logs first, normalise them to one schema, write and tune correlation rules, measure alert quality, keep enough retention, and make sure every alert has an owner.')}
{viz('ehsiem')}
''', kw=['SOC', 'security operations centre', 'SIEM', 'log management', 'alerts', 'alert fatigue', 'Target 2013', 'FireEye', 'Equifax 2017', 'expired certificate', 'visibility'])

K.lesson('sources', 'Which logs to collect first', f'''
{talk('Collecting everything is expensive and slow, so start with the sources that answer the most questions. Identity logs come first, because almost every attack uses an account: Active Directory domain controllers, Entra ID sign ins and multi factor events. Then endpoint data from EDR or Sysmon, which shows what ran. Then network edges: firewall, VPN, web proxy and DNS logs. Then email security logs, cloud audit logs such as AWS CloudTrail and Azure activity logs, and finally the logs of your most important business applications. Make sure every source uses accurate time from NTP and record times in UTC, because a timeline built from clocks that disagree is very hard to read.')}
{table(['Priority', 'Source', 'Answers questions like'], [
    ['1', 'Identity: AD, Entra ID, MFA', 'Who signed in, from where, and did MFA pass'],
    ['2', 'Endpoint: EDR, Sysmon', 'What ran, what it started, what it touched'],
    ['3', 'Network edge: firewall, VPN, proxy, DNS', 'What talked to the internet, and where'],
    ['4', 'Email security', 'Who received a harmful message, and who clicked'],
    ['5', 'Cloud audit: CloudTrail, Azure activity, Google Cloud audit logs', 'Who changed what in the cloud'],
    ['6', 'Key business applications', 'Who read or changed important data']])}
''', kw=['log sources', 'identity logs', 'EDR logs', 'firewall logs', 'DNS logs', 'proxy logs', 'email logs', 'CloudTrail', 'Azure activity log', 'NTP', 'UTC', 'time sync'])

K.lesson('normalise', 'Parsing and normalising: one schema for every log', f'''
{talk('Every product writes logs in its own way: one says src_ip, another IpAddress, another just puts the address in the middle of a sentence. A SIEM parses each log and maps its fields to one common schema, so one search covers all of them. Elastic uses the Elastic Common Schema, or ECS, with names like source.ip, user.name and host.name. Microsoft Sentinel uses its own normalised tables, and Splunk uses the Common Information Model. Whatever the schema, the idea is the same, and getting it right early saves endless trouble later.')}
{run('normalise')}
''', kw=['parsing', 'normalisation', 'Elastic Common Schema', 'ECS', 'source.ip', 'user.name', 'Common Information Model', 'CIM', 'ASIM', 'field mapping'])

K.lesson('rules', 'Correlation rules: connecting events', f'''
{talk('Single events are rarely enough. A correlation rule connects events over time: many failed sign ins followed by a success, a new admin account followed by a log being cleared, or one user signing in from two places too far apart. Rules need a time window, a grouping field such as the source address or user, and a threshold. Wazuh writes rules in XML, Microsoft Sentinel uses KQL queries, Splunk uses SPL, and Elastic offers several query languages. Chapter 1.2 shows how to write rules once in Sigma and convert them for any of these.')}
{run('correlate')}
{show('A Wazuh correlation rule', WAZUH, {3: 'Level 10 of 15, firing when the next condition is met 5 times in 600 seconds.', 4: 'Builds on Wazuh’s own rule 5716, an SSH authentication failure.', 5: 'All five must come from the same source address.', 8: 'Tags the alert with the ATT&CK technique for brute force.'}, 'html')}
{show('The same idea in Microsoft Sentinel', KQL, {3: 'Keep only failed sign ins. ResultType 0 means success.', 4: 'Count failures and distinct users per address in 10 minute windows.', 5: 'Only keep the busy ones.'}, 'text')}
{run('travel')}
''', kw=['correlation', 'correlation rules', 'time window', 'threshold', 'grouping', 'Wazuh rules', 'local_rules.xml', 'rule level', 'KQL', 'Microsoft Sentinel', 'SPL', 'Splunk', 'impossible travel', 'haversine'])

K.lesson('tuning', 'Alert quality: base rates, tuning and fatigue', f'''
{talk('Real attacks are rare compared with normal activity. This is called the base rate, and it means even a very accurate rule can produce mostly false alarms. In the worked example below, a rule that catches 99% of attacks and is wrong only 1% of the time still produces about 100 false alarms for every real one. That is how alert fatigue happens, and how a real alert can be missed among noise, as at Target. The cure is context and tuning: combine signals, such as a failure followed by a success from a new country without MFA, add allow lists for known harmless sources, and review every rule regularly. Track how many alerts each rule raises and how many turn out to be real.')}
{run('base_rate')}
{eq('precision = true alerts / (true alerts + false alerts)')}
{table(['Measure', 'Meaning', 'Good direction'], [
    ['Precision', 'Share of alerts that are real', 'Higher'],
    ['Alerts per analyst per day', 'Workload', 'Manageable, often under a few dozen'],
    ['MTTD, mean time to detect', 'From start of attack to first alert', 'Lower'],
    ['MTTR, mean time to respond', 'From alert to containment', 'Lower'],
    ['Rules never fired in a year', 'Possibly broken or useless rules', 'Review them']])}
''', kw=['base rate', 'false positives', 'precision', 'alert fatigue', 'tuning', 'allow list', 'MTTD', 'MTTR', 'SOC metrics', 'Bayes'])

K.lesson('store', 'Storage, retention and protecting the logs', f'''
{talk('Logs are evidence, and intruders know it. Send them off each computer quickly, so deleting local logs does not erase the record, and limit who can change or delete them in the SIEM. Plan storage in tiers: recent data in fast, searchable storage, and older data in cheaper storage that is slower to search. Many intrusions are found weeks or months after they began, so keep the most valuable logs, such as identity, EDR and cloud audit logs, for at least a year where law and budget allow. Check your local laws and regulations too, because some set minimum retention periods for certain logs.')}
{run('retention')}
''', kw=['retention', 'hot storage', 'cold storage', 'log integrity', 'tamper resistant logs', 'evidence', 'compliance', 'storage tiers'])

K.lesson('tools', 'Choosing a SIEM', f'''
{versus('Popular SIEM choices', ['', 'Wazuh', 'Elastic Security', 'Microsoft Sentinel', 'Splunk'], [
    ['Licence', 'Free, open source', 'Free basic tier, paid features', 'Cloud service, pay per GB', 'Commercial'],
    ['Query language', 'Rules in XML, search in the dashboard', 'KQL, EQL, ES|QL', 'KQL', 'SPL'],
    ['Agents', 'Wazuh agent', 'Elastic Agent with Fleet', 'Azure Monitor agent and connectors', 'Universal Forwarder'],
    ['Good for', 'Labs, small teams, learning', 'Teams already using Elastic', 'Microsoft heavy companies', 'Large enterprises']],
    'For learning, Wazuh or Elastic in a home lab costs nothing but time.')}
{note('Whatever you choose, the hard part is not the product. It is choosing sources, writing good rules, tuning them, and making sure someone acts on every alert.', 'tip')}
''', kw=['Wazuh', 'Elastic Security', 'Kibana', 'Microsoft Sentinel', 'Splunk', 'SIEM comparison', 'EQL', 'ES|QL', 'Universal Forwarder', 'Fleet'])

K.lesson('setup', 'Setting it up: Wazuh in a home lab', f'''
{setup('A single machine Wazuh lab', [
    ['Machine', 'An Ubuntu Server LTS virtual machine with at least 4 CPU cores, 8 GB of memory and 50 GB of disk, on your lab network only.'],
    ['Install', 'Follow the Wazuh quickstart guide on wazuh.com. It downloads one install script and runs it with the <code>-a</code> option to install the server, indexer and dashboard together. Save the admin password it prints.'],
    ['Open the dashboard', 'Browse to <code>https://your-lab-server</code> and sign in as admin.'],
    ['Add an agent', 'In the dashboard choose Deploy new agent, pick the operating system of a lab machine, and run the commands it shows on that machine.'],
    ['Make some events', 'On the lab agent, fail an SSH or Windows sign in a few times on purpose, then find the alerts under Threat Hunting or Security events.'],
    ['Add your rule', 'Edit <code>/var/ossec/etc/rules/local_rules.xml</code> with the rule from this chapter, then <code>sudo systemctl restart wazuh-manager</code>.'],
    ['Alternative', 'Elastic offers a free trial and a local install. Its Fleet page enrols Elastic Agents in a similar way.']])}
{lab('With Wazuh running, fail to sign in to your own lab machine six times in a row, then sign in correctly. Find the individual failures, then your correlation alert. Change the frequency to 3 and see how the number of alerts changes.')}
''', kw=['setup', 'Wazuh quickstart', 'wazuh-install', 'Wazuh dashboard', 'Wazuh agent', 'deploy new agent', 'local_rules.xml', 'wazuh-manager', 'Elastic Fleet', 'home lab'])

K.lesson('teams', 'Red, Blue and Purple on the SIEM', f'''
{teams('With written permission, records the exact time and method of every agreed test action, so the SOC can check what its logs and rules saw.',
       'Runs the SIEM: onboards sources, keeps parsers working, writes and tunes rules, watches alert quality, and makes sure every alert reaches an owner.',
       'Replays agreed test actions and compares them with the SIEM timeline, then fixes missing sources, broken parsers and silent rules one by one.')}
{detect('SIEM health signals', [
    ['A source stops sending logs', 'SIEM source health dashboard', 'Fix the forwarder or agent, check for tampering'],
    ['Parsing errors rise', 'Ingest pipeline errors', 'Update the parser after product changes'],
    ['A rule fires hundreds of times a day', 'Rule statistics', 'Tune or split it'],
    ['A rule never fires', 'Rule statistics', 'Test it with a purple team action'],
    ['Clocks disagree between sources', 'Timestamp comparison', 'Fix NTP on the source']])}
''', kw=['red team', 'blue team', 'purple team', 'source health', 'parser errors', 'rule statistics'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows what a SIEM is and why logs matter. A student runs Wazuh or Elastic at home and writes a first rule. A professional runs the SIEM for a company, tunes rules and measures alert quality. An expert designs logging strategy across many teams and clouds, balancing cost, coverage and speed.')}
{ladder(
    '<p>What logs are, what a SIEM does, why time and central storage matter.</p>',
    '<p>Wazuh or Elastic lab, agents, normalised fields, a correlation rule.</p>',
    '<p>Source priorities, parsers, KQL or SPL, base rate thinking, MTTD and MTTR, retention planning.</p>',
    '<p>Logging strategy, detection as code, cost control at large scale, purple team driven coverage.</p>')}
{grow('Explain what a SIEM does.', 'Run a SIEM lab with your own rule.', 'Run and tune a company SIEM.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: Target 2013 alerts not acted on, Equifax 2017 blind for 19 months from an expired certificate. Tools need sources, rules and people.',
    '<b>Sources first</b>: identity, endpoint, network edge, email, cloud audit, key apps. NTP and UTC everywhere.',
    '<b>Normalise</b>: one schema such as ECS, so one search covers every source.',
    '<b>Correlate</b>: window, grouping field and threshold. Wazuh XML, KQL, SPL. Impossible travel.',
    '<b>Quality</b>: base rate means context beats raw accuracy. Track precision, MTTD, MTTR and silent rules.',
    '<b>Keep</b>: send logs off hosts fast, protect them, keep the valuable ones a year where possible.'],
    'SOC 1.2: detection engineering with Sigma.')}
{files('Two tasks: a log normaliser and a failure then success detector.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a SIEM do?', ['Blocks viruses', 'Collects and analyses security logs from many systems and raises alerts', 'Backs up files', 'Sends email'], 1, 'Central view.', 'It also stores logs as evidence.')
K.quiz('e', 'What is a SOC?', ['A sock', 'A security operations centre, the team that watches and responds', 'A firewall', 'A programming language'], 1, 'Team.', 'It runs the SIEM.')
K.quiz('e', 'Why send logs off each computer quickly?', ['To save power', 'So intruders cannot erase the only copy', 'It is faster', 'No reason'], 1, 'Evidence.', 'Clearing local logs is a common step.')
K.quiz('e', 'Which logs are usually most valuable first?', ['Printer logs', 'Identity sign in logs', 'Screen saver logs', 'Font logs'], 1, 'Accounts.', 'Almost every attack uses an account.')
K.quiz('m', 'What is normalisation?', ['Deleting logs', 'Mapping fields from different formats to one common schema', 'Encrypting logs', 'Printing logs'], 1, 'One schema.', 'ECS is one example.')
K.quiz('m', 'What is alert fatigue?', ['Tired servers', 'So many alerts, mostly false, that real ones get missed', 'A broken SIEM', 'Low disk'], 1, 'Noise.', 'Tuning and context fix it.')
K.quiz('m', 'What three parts does a correlation rule need?', ['Colour, font, size', 'A time window, a grouping field and a threshold', 'Only a name', 'A password'], 1, 'When, who, how many.', 'For example 5 failures per address in 10 minutes.')
K.quiz('m', 'Why use UTC and NTP on every source?', ['Fashion', 'So events from different systems line up in one timeline', 'It is required by Linux', 'To save space'], 1, 'Timelines.', 'Mixed clocks make investigations very hard.')
K.quiz('m', 'Which query language does Microsoft Sentinel use?', ['SPL', 'KQL', 'SQL only', 'YARA'], 1, 'Kusto.', 'Splunk uses SPL.')
K.quiz('h', 'A rule catches 99% of attacks with 1% false positives, and 1 in 10,000 events is bad. Roughly what share of alerts are real?', ['99%', 'About 1%', '50%', '0%'], 1, 'Base rate.', 'Rare events make false alarms dominate.')
K.quiz('h', 'What does MTTD measure?', ['Disk speed', 'Mean time from an attack starting to its detection', 'Mean time to delete', 'Memory'], 1, 'Detect.', 'MTTR measures time to respond.')
K.quiz('h', 'In Wazuh, what range of IDs is used for your own custom rules?', ['1 to 100', 'From 100000 up', 'Negative numbers', 'Any'], 1, 'Local rules.', 'Avoids clashes with built in rules.')
K.quiz('x', 'What helped hide the Equifax data theft in 2017?', ['A new firewall', 'An expired certificate on a traffic inspection device', 'A power cut', 'Too many staff'], 1, 'Certificate.', 'It had expired 19 months earlier.')
K.quiz('x', 'What was the main lesson from Target 2013 for SOCs?', ['Buy more tools', 'Alerts must be triaged and acted on, not just raised', 'Turn off alerts', 'Log less'], 1, 'Act.', 'The detection system had fired.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A SIEM receives 96 GB a day. How much in a 30 day month?', '2880', '96 &times; 30.', ['Per day: 96.', 'Days: 30.', eq('2,880 GB')], check=2880)
K.calc('e', '120 alerts a day, 18 real. What percent are real?', '15', '18 / 120.', ['Real: 18.', '/ 120 = 0.15.', eq('15%')], check=15)
K.calc('e', 'An attack started at 02:10 and was detected at 05:40. How many minutes to detect?', '210', '3 hours 30 minutes.', ['3 hours = 180 minutes.', 'Plus 30.', eq('210 minutes')], check=210)
K.calc('m', 'Base rate: 1,000,000 events, 1 in 10,000 bad, 99% caught. How many true alerts?', '99', '100 &times; 0.99.', ['Bad events: 100.', 'Caught: 99%.', eq('99')], check=99)
K.calc('m', 'Same example: 1% false positive rate on the 999,900 normal events. How many false alarms?', '9999', '999,900 &times; 0.01.', ['Normal events: 999,900.', '&times; 0.01.', eq('9,999')], check=9999)
K.calc('m', 'Precision from 99 true and 9,999 false alarms, as a percent to 2 decimals?', '0.98', '99 / 10,098.', ['Total alerts: 10,098.', '99 / 10,098 &asymp; 0.0098.', eq('&asymp; 0.98%')], check=round(99 / 10098 * 100, 2))
K.calc('h', 'Bengaluru to London is about 8,000 km. Two sign ins are 90 minutes apart. Speed in km/h?', '5333', '8,000 / 1.5.', ['90 minutes = 1.5 hours.', '8,000 / 1.5 = 5,333.3.', eq('&asymp; 5,333 km/h, impossible')], check=round(8000 / 1.5))
K.calc('h', 'Logs: 96 GB a day, 30 days hot at 0.10 per GB per month, 335 more days cold at 0.01 per GB per month. Monthly cost once full? Hot holds 30 days, cold holds 335 days.', '609.6', 'Hot 2,880 GB, cold 32,160 GB.', ['Hot: 96 &times; 30 = 2,880 GB &times; 0.10 = 288.', 'Cold: 96 &times; 335 = 32,160 GB &times; 0.01 = 321.6.', eq('288 + 321.6 = 609.6')], check=round(96 * 30 * 0.10 + 96 * 335 * 0.01, 1))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('normal', 'e', 'A log normaliser',
         '<p>Write <code>parse(line)</code> for lines like <code>"Failed password for root from 203.0.113.7 port 50122 ssh2"</code> or <code>"Accepted publickey for asha from 198.51.100.20 port 61002 ssh2"</code>. Return a dict with keys <code>"user.name"</code>, <code>"source.ip"</code> and <code>"event.outcome"</code> (<code>"failure"</code> or <code>"success"</code>). Return None for other lines.</p>',
         '''
import re

def parse(line):
    # your code here
    pass
''', [('parse("Failed password for root from 203.0.113.7 port 50122 ssh2")', {'user.name': 'root', 'source.ip': '203.0.113.7', 'event.outcome': 'failure'}),
      ('parse("Accepted publickey for asha from 198.51.100.20 port 61002 ssh2")', {'user.name': 'asha', 'source.ip': '198.51.100.20', 'event.outcome': 'success'}),
      ('parse("hello")', None)],
         '''
import re

def parse(line):
    m = re.search(r"(Failed|Accepted) \\S+ for (\\S+) from (\\S+)", line)
    if not m:
        return None
    return {"user.name": m.group(2), "source.ip": m.group(3),
            "event.outcome": "failure" if m.group(1) == "Failed" else "success"}
''', 'One regular expression with three groups.', '<p>Every SIEM has hundreds of parsers like this.</p>')
K.assign('failsucc', 'm', 'A failure then success detector',
         '<p>Write <code>detect(events, n, window)</code>. events is a time ordered list of (minute, ip, outcome) with outcome <code>"fail"</code> or <code>"success"</code>. Return a list of (minute, ip) for each success that follows at least n failures from the same ip within the last window minutes (inclusive).</p>',
         '''
def detect(events, n, window):
    # your code here
    pass
''', [('detect([(0, "a", "fail"), (1, "a", "fail"), (2, "a", "success")], 2, 10)', [(2, 'a')]),
      ('detect([(0, "a", "fail"), (20, "a", "fail"), (21, "a", "success")], 2, 10)', []),
      ('detect([(0, "a", "fail"), (1, "b", "success")], 1, 10)', [])],
         '''
def detect(events, n, window):
    fails, out = {}, []
    for t, ip, outcome in events:
        recent = [x for x in fails.get(ip, []) if t - x <= window]
        fails[ip] = recent
        if outcome == "fail":
            fails[ip].append(t)
        elif len(recent) >= n:
            out.append((t, ip))
    return out
''', 'Keep a list of recent failure times per address and drop old ones as you go.', '<p>This is the heart of many brute force and password spraying rules.</p>')

K.must('Why', 'SIEM collects, normalises, correlates, alerts and stores. Target 2013 alerts not acted on, Equifax 2017 expired inspection certificate.')
K.must('Sources', 'Identity, endpoint, network edge, email, cloud audit, key apps, in that order. NTP and UTC everywhere.')
K.must('Rules', 'Normalise to one schema (ECS), then correlate with window, grouping field and threshold. Wazuh XML, KQL, SPL, impossible travel.')
K.must('Quality', 'Base rate: rare attacks mean false alarms dominate. Add context, tune, measure precision, MTTD, MTTR and silent rules.')
K.must('Storage', 'Ship logs off hosts fast, protect them, hot and cold tiers, keep identity, EDR and cloud audit about a year.')

T = K.topic(
    slug='eh-siem', topic='eh-siem', step=(1, 'Seeing and detecting', 'eh-s1', 'Collecting logs in a SIEM, writing detection rules with Sigma, hunting for threats and setting traps with deception.', 'Security operations'),
    title='SIEM and log management: collecting, normalising, correlating and tuning alerts with Wazuh, Elastic and Sentinel', short='SIEM', badge='1.1', minutes=90,
    lead='How a security operations centre turns millions of log lines into a few useful alerts: choosing sources, normalising with ECS, correlation rules in Wazuh and KQL, impossible travel, base rates and alert fatigue, retention, and a Wazuh home lab.',
    desc='SIEM, SOC, log management, Wazuh, Elastic Security, ECS, Microsoft Sentinel, KQL, Splunk, SPL, correlation rules, impossible travel, base rate, alert fatigue, precision, MTTD, MTTR, retention, NTP, Target 2013, Equifax 2017',
    summary='Why a SIEM, log sources, normalisation, correlation rules, alert quality, storage, tool choice, a Wazuh lab and team roles.',
    keywords=['SIEM', 'Wazuh', 'correlation', 'alert fatigue', 'KQL', 'log retention'],
    recap='<p>Collect the right logs, normalise them, correlate with windows and thresholds, tune for precision, keep logs safe and long enough, and make sure every alert has an owner.</p>',
    added='2026-12-02')
