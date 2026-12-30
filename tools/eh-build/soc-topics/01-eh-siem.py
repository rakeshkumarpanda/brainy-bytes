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
<h3>Five neighbours who each know one thing</h3>
<p>In a street of terraced houses there was a burglary. The next day the neighbours are standing together. &ldquo;Yesterday a white van was here, I had never seen it before,&rdquo; says one. &ldquo;Somebody rang at my door and asked for a Mr Hansen,&rdquo; says the second. &ldquo;My dog barked at two.&rdquo; &ldquo;The street lamp at the corner was suddenly broken.&rdquo; &ldquo;I saw somebody with a torch, I thought it was you.&rdquo;</p>
<p>Each of them had noticed something, and each had thought, &ldquo;It will be nothing.&rdquo; If they had told each other the evening before, then somebody would have called the police.</p>
<p>In a company the neighbours are the computers. The firewall has seen something, the mail server too, the laptop in accounts as well. Each writes it in its own diary and thinks nothing more of it. A SIEM is the place where all the diaries come together. And a SOC is the group of people who read them.</p>
{risk('Without central logging, attacks go unseen, investigations have no evidence, and intruders can delete local logs. With a badly tuned SIEM, real alerts drown in noise, which is called alert fatigue.')}
{wwh('A SIEM collects, normalises, correlates and stores security logs, and raises alerts for analysts.',
     'Attacks leave traces across many systems, and only a central view can connect them and keep the evidence safe.',
     'Collect the most valuable logs first, normalise them to one schema, write and tune correlation rules, measure alert quality, keep enough retention, and make sure every alert has an owner.')}
<h3>Two companies that had the diaries</h3>
<p>At Target there were alerts in 2013. They had been seen and set aside. At Equifax it was different in 2017. There a device that was to look into the encrypted traffic had stopped looking, since a certificate had expired. For 19 months. Nobody had noticed, because it did not report anything, and everybody took this as good news. When somebody renewed the certificate, the device saw the theft on the same day.</p>
<p>So one can fail in two ways. One hears the bell and does not get up. Or the bell is broken, and one is pleased about the silence.</p>
{viz('ehsiem')}
<h3>Eight addresses and one regulator</h3>
<p>In the animation there is a simple rule. If an address fails to log in N times and then succeeds, raise an alert. With N = 5 there are eight cases. Two real attacks are caught. A front desk computer that twelve people use also sets it off, that is a false alarm. And one gets through, since somebody only needed four attempts.</p>
<p>Now move the regulator. At 3 all the real ones are caught, and in return two harmless ones are too. At 8 there is almost silence, and two real ones have got through. There is no position at which everything is right. This is not a mistake in the rule. This is the question of this profession, and it has to be answered by somebody for each rule. How many false alarms is one missed attack worth to us?</p>
''', kw=['SOC', 'security operations centre', 'SIEM', 'log management', 'alerts', 'alert fatigue', 'Target 2013', 'FireEye', 'Equifax 2017', 'expired certificate', 'visibility'])

K.lesson('sources', 'Which logs to collect first', f'''
<h3>Whom does one ask first</h3>
<p>After the burglary the police do not question the whole town. They first ask those who live opposite.</p>
{table(['Priority', 'Source', 'Answers questions like'], [
    ['1', 'Identity: AD, Entra ID, MFA', 'Who signed in, from where, and did MFA pass'],
    ['2', 'Endpoint: EDR, Sysmon', 'What ran, what it started, what it touched'],
    ['3', 'Network edge: firewall, VPN, proxy, DNS', 'What talked to the internet, and where'],
    ['4', 'Email security', 'Who received a harmful message, and who clicked'],
    ['5', 'Cloud audit: CloudTrail, Azure activity, Google Cloud audit logs', 'Who changed what in the cloud'],
    ['6', 'Key business applications', 'Who read or changed important data']])}
<h3>Why identity comes first</h3>
<p>If you could only have one single diary, then take the one in which the logins stand. Hardly any attack gets by without somebody at some time appearing as somebody. From this one diary you can see who was where at what time.</p>
<p>Then the computers, since there you see what they did. Then the edge, with whom they spoke. With these three one can already tell most of the stories in this course. The rest makes them more precise.</p>
<p>Resist the temptation to collect everything because it is technically possible. It costs money per gigabyte, it makes the search slow, and one feels safe without being so. For each source ask, &ldquo;Which question does it answer that none of the others can answer?&rdquo;</p>
<h3>The clocks</h3>
<p>One neighbour says, &ldquo;At two.&rdquo; The other says, &ldquo;At one.&rdquo; Did they see the same thing? One of the two had not set the clock back in October.</p>
<p>For a story one needs the order. If a server is four minutes slow, then in your notes the thief first has the loot and only then opens the door. So all of the devices fetch their time from the same place, and everything is recorded in UTC, one and the same time for the whole world. This is a dull task for one morning, and on the worst day of the year you will be grateful to yourself for it.</p>
''', kw=['log sources', 'identity logs', 'EDR logs', 'firewall logs', 'DNS logs', 'proxy logs', 'email logs', 'CloudTrail', 'Azure activity log', 'NTP', 'UTC', 'time sync'])

K.lesson('normalise', 'Parsing and normalising: one schema for every log', f'''
<h3>The same thing in three languages</h3>
<p>One neighbour says, &ldquo;A white van.&rdquo; The second, &ldquo;Un camion blanc.&rdquo; The third, &ldquo;Some delivery truck, light coloured.&rdquo; Whoever searches for &ldquo;white van&rdquo; finds one.</p>
{run('normalise')}
<h3>One word for all</h3>
<p>Three devices reported something. In the first it had been <code>src=</code>, in the second <code>IpAddress</code>, in the third the address stood in the middle of a sentence. Now in all three lines it says <code>source.ip</code>. And lo and behold, it is the same address three times, <code>203.0.113.7</code>. It tried it at a web server, then at a Windows computer, and then at the firewall with the number for remote control.</p>
<p>Individually three little things. Together somebody who is going from door to door.</p>
<p>This translating is the least glamorous work in the entire field and one of the most important. After each update by a manufacturer something is called differently, and the translation goes wrong quietly. The line arrives, but the field is empty. Then the rule searches for something that no longer exists, and says nothing. So measure how many lines arrive with empty fields.</p>
''', kw=['parsing', 'normalisation', 'Elastic Common Schema', 'ECS', 'source.ip', 'user.name', 'Common Information Model', 'CIM', 'ASIM', 'field mapping'])

K.lesson('rules', 'Correlation rules: connecting events', f'''
<h3>The sentence with &ldquo;and then&rdquo;</h3>
<p>A single event is a word. A rule is a sentence, and the most important words in it are &ldquo;and then&rdquo;. &ldquo;Somebody fails five times, and then they succeed.&rdquo; &ldquo;Somebody is given administrator rights, and then the log is deleted.&rdquo;</p>
{run('correlate')}
<h3>Two that succeeded</h3>
<p>In minute 6 the address <code>198.51.100.20</code> logs in, before that there was one failure. Normal. In minute 8 <code>203.0.113.7</code> manages it, after five failures in ten minutes. ALERT.</p>
<p>The rule needs three details. In what period of time, here ten minutes. Counted by what, here by address. And from how many onwards. If somebody forgets the second, then the failures of the whole company are added together, and on Monday morning at nine the bell rings.</p>
{show('A Wazuh correlation rule', WAZUH, {3: 'Level 10 of 15, firing when the next condition is met 5 times in 600 seconds.', 4: 'Builds on Wazuh’s own rule 5716, an SSH authentication failure.', 5: 'All five must come from the same source address.', 8: 'Tags the alert with the ATT&CK technique for brute force.'}, 'html')}
{show('The same idea in Microsoft Sentinel', KQL, {3: 'Keep only failed sign ins. ResultType 0 means success.', 4: 'Count failures and distinct users per address in 10 minute windows.', 5: 'Only keep the busy ones.'}, 'text')}
<h3>Two dialects</h3>
<p>The first is a rule for Wazuh, the second for Microsoft Sentinel. They look very different, and they say the same thing. In line 3 of the first there is the threshold and the period, in line 5 &ldquo;from the same address&rdquo;. In the second line 4 counts and line 5 keeps the busy ones. If you understand the idea, then you can read any dialect. The next chapter is about how one only has to write it once.</p>
{run('travel')}
<h3>Faster than an aeroplane</h3>
<p>Asha in Bengaluru, and one and a half hours later in London. 8,035 kilometres. That is 5,357 kilometres per hour. Not even a fighter jet can do that.</p>
<p>And nevertheless the last line of the program advises you to stay calm. Perhaps the company sends its traffic through a computer in London. Then half of the staff fly to London every morning without getting up. So one writes down one&rsquo;s own detours, and after that the rule is useful.</p>
''', kw=['correlation', 'correlation rules', 'time window', 'threshold', 'grouping', 'Wazuh rules', 'local_rules.xml', 'rule level', 'KQL', 'Microsoft Sentinel', 'SPL', 'Splunk', 'impossible travel', 'haversine'])

K.lesson('tuning', 'Alert quality: base rates, tuning and fatigue', f'''
<h3>The smoke detector above the toaster</h3>
<p>Somebody has hung up a smoke detector above the toaster. It goes off every morning. In the first week one gets a fright. In the third one waves a towel without getting off the chair. After six weeks one takes out the battery. One night there is a fire.</p>
{run('base_rate')}
<h3>99 percent right and yet almost always wrong</h3>
<p>This is the most important calculation in the entire chapter, and almost everybody is surprised by it. The rule is excellent. It recognises 99 out of 100 real attacks, and it errs with only one in a hundred harmless events.</p>
<p>But there are a million events, and only 100 of them are attacks. One percent of the remaining 999,900 are 9,999 false alarms. Against them stand 99 real ones. If the bell rings, then in 99 out of 100 cases it is nothing.</p>
{eq('precision = true alerts / (true alerts + false alerts)')}
<p>It is not the rule that is bad. It is the rarity of the evil that makes it so. Think of a test for an extremely rare illness. Even with a very good test most people with a positive result are healthy.</p>
<h3>What helps</h3>
<p>Not working faster. Nobody can look carefully at 10,000 alerts. What helps is asking for a second sign. Failed and then succeeded, good. And in addition from a country in which this person has never been. And the second factor was missing as well. Each additional condition throws out the harmless ones, since these seldom have all three at the same time.</p>
{table(['Measure', 'Meaning', 'Good direction'], [
    ['Precision', 'Share of alerts that are real', 'Higher'],
    ['Alerts per analyst per day', 'Workload', 'Manageable, often under a few dozen'],
    ['MTTD, mean time to detect', 'From start of attack to first alert', 'Lower'],
    ['MTTR, mean time to respond', 'From alert to containment', 'Lower'],
    ['Rules never fired in a year', 'Possibly broken or useless rules', 'Review them']])}
<p>The first line in the table should be on a sheet of paper on the wall for each rule. How often did it ring, how often was it real. A rule that rang 600 times in a month and was right twice does more harm than one that does not exist. It teaches people not to listen.</p>
''', kw=['base rate', 'false positives', 'precision', 'alert fatigue', 'tuning', 'allow list', 'MTTD', 'MTTR', 'SOC metrics', 'Bayes'])

K.lesson('store', 'Storage, retention and protecting the logs', f'''
<h3>How far back can you turn the pages</h3>
<p>A customer calls. &ldquo;There is an entry on my bill from March that I do not understand.&rdquo; It is November. If you only keep the last 30 days, then you cannot say anything except, &ldquo;I am sorry.&rdquo;</p>
<p>With burglars it is similar. Often weeks or months go by before anybody notices. The most interesting day is the first one, and that is the one which has long since been deleted.</p>
{run('retention')}
<h3>96 gigabytes a day</h3>
<p>This makes 35,040 for a year. Keeping all of it in the fast storage would be expensive. So one makes two shelves. In front, within reach, the last 30 days, 2,880 gigabytes. At the back in the cellar the rest, cheap and slow. In an emergency one waits half an hour for it, and that is all right.</p>
<p>And not everything has to stay for a year. Who logged in when, for a year. Each single web page that somebody opened, perhaps for 30 days. Here one does not only ask what is useful but also what is permitted. These diaries contain what people do all day long. In many countries there are rules about how long one may keep this and who may look at it.</p>
<h3>Diaries that nobody can tear pages out of</h3>
<p>The lines have to leave the computer immediately. In the same second. Whoever gets in first of all likes to delete what tells of them. If a copy is already standing somewhere else, then the empty page is the best clue there is. And the person who administers the servers should not be the same one who can delete in the collection.</p>
''', kw=['retention', 'hot storage', 'cold storage', 'log integrity', 'tamper resistant logs', 'evidence', 'compliance', 'storage tiers'])

K.lesson('tools', 'Choosing a SIEM', f'''
<h3>Four kitchens</h3>
{versus('Popular SIEM choices', ['', 'Wazuh', 'Elastic Security', 'Microsoft Sentinel', 'Splunk'], [
    ['Licence', 'Free, open source', 'Free basic tier, paid features', 'Cloud service, pay per GB', 'Commercial'],
    ['Query language', 'Rules in XML, search in the dashboard', 'KQL, EQL, ES|QL', 'KQL', 'SPL'],
    ['Agents', 'Wazuh agent', 'Elastic Agent with Fleet', 'Azure Monitor agent and connectors', 'Universal Forwarder'],
    ['Good for', 'Labs, small teams, learning', 'Teams already using Elastic', 'Microsoft heavy companies', 'Large enterprises']],
    'For learning, Wazuh or Elastic in a home lab costs nothing but time.')}
<p>People ask for the best one. It is like with kitchens. In all four one can cook well, and in all four one can let something burn. If your company lives in Microsoft&rsquo;s cloud, then the third is obvious. If you want to learn and have no money, then one of the first two. In your application nobody will ask whether you know a certain product. They ask whether you can explain why a rule rings too often.</p>
<p>What makes the difference in everyday life is not in the table. How long does a search take when something is burning? And who looks after it? A SIEM is not a device that one puts up. It is a garden. Whoever has no gardener should rather buy the service from somebody who has some.</p>
{note('Whatever you choose, the hard part is not the product. It is choosing sources, writing good rules, tuning them, and making sure someone acts on every alert.', 'tip')}
''', kw=['Wazuh', 'Elastic Security', 'Kibana', 'Microsoft Sentinel', 'Splunk', 'SIEM comparison', 'EQL', 'ES|QL', 'Universal Forwarder', 'Fleet'])

K.lesson('setup', 'Setting it up: Wazuh in a home lab', f'''
<h3>Your own control room</h3>
<p>A single virtual machine is enough. It takes an hour, mostly spent waiting.</p>
{setup('A single machine Wazuh lab', [
    ['Machine', 'An Ubuntu Server LTS virtual machine with at least 4 CPU cores, 8 GB of memory and 50 GB of disk, on your lab network only.'],
    ['Install', 'Follow the Wazuh quickstart guide on wazuh.com. It downloads one install script and runs it with the <code>-a</code> option to install the server, indexer and dashboard together. Save the admin password it prints.'],
    ['Open the dashboard', 'Browse to <code>https://your-lab-server</code> and sign in as admin.'],
    ['Add an agent', 'In the dashboard choose Deploy new agent, pick the operating system of a lab machine, and run the commands it shows on that machine.'],
    ['Make some events', 'On the lab agent, fail an SSH or Windows sign in a few times on purpose, then find the alerts under Threat Hunting or Security events.'],
    ['Add your rule', 'Edit <code>/var/ossec/etc/rules/local_rules.xml</code> with the rule from this chapter, then <code>sudo systemctl restart wazuh-manager</code>.'],
    ['Alternative', 'Elastic offers a free trial and a local install. Its Fleet page enrols Elastic Agents in a similar way.']])}
{lab('With Wazuh running, fail to sign in to your own lab machine six times in a row, then sign in correctly. Find the individual failures, then your correlation alert. Change the frequency to 3 and see how the number of alerts changes.')}
<h3>The most beautiful minute</h3>
<p>You deliberately enter a wrong password six times on your own machine. Then the right one. You switch over to the other screen. There they stand, six lines, and then a seventh that says, &ldquo;This belongs together.&rdquo; You have just been the burglar and the neighbour at the same time.</p>
<p>Then change the 5 to a 3 and work normally for a day. At some time the bell will ring because you had a cup of coffee in one hand. In this moment you understand the whole lesson about tuning.</p>
''', kw=['setup', 'Wazuh quickstart', 'wazuh-install', 'Wazuh dashboard', 'Wazuh agent', 'deploy new agent', 'local_rules.xml', 'wazuh-manager', 'Elastic Fleet', 'home lab'])

K.lesson('teams', 'Red, Blue and Purple on the SIEM', f'''
<h3>Comparing diaries</h3>
{teams('With written permission, records the exact time and method of every agreed test action, so the SOC can check what its logs and rules saw.',
       'Runs the SIEM: onboards sources, keeps parsers working, writes and tunes rules, watches alert quality, and makes sure every alert reaches an owner.',
       'Replays agreed test actions and compares them with the SIEM timeline, then fixes missing sources, broken parsers and silent rules one by one.')}
<p>For one afternoon Red keeps its own diary, to the minute. &ldquo;14:03, five wrong passwords on server 2. 14:11, new account created.&rdquo; At four o&rsquo;clock both are laid side by side.</p>
<p>Typically of eight actions six are in the SIEM. Two rang the bell. One of the missing ones is missing because the server had not been sending anything for three weeks. Nobody had noticed. And one is there but at 15:11 instead of 14:11, because this server lives in winter time.</p>
{detect('SIEM health signals', [
    ['A source stops sending logs', 'SIEM source health dashboard', 'Fix the forwarder or agent, check for tampering'],
    ['Parsing errors rise', 'Ingest pipeline errors', 'Update the parser after product changes'],
    ['A rule fires hundreds of times a day', 'Rule statistics', 'Tune or split it'],
    ['A rule never fires', 'Rule statistics', 'Test it with a purple team action'],
    ['Clocks disagree between sources', 'Timestamp comparison', 'Fix NTP on the source']])}
<p>The first line in this table should be your very first rule, before all the clever ones. &ldquo;A source that normally speaks has been silent for an hour.&rdquo; At Equifax this one sentence would have been worth 19 months.</p>
''', kw=['red team', 'blue team', 'purple team', 'source health', 'parser errors', 'rule statistics'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>What logs are, what a SIEM does, why time and central storage matter.</p>',
    '<p>Wazuh or Elastic lab, agents, normalised fields, a correlation rule.</p>',
    '<p>Source priorities, parsers, KQL or SPL, base rate thinking, MTTD and MTTR, retention planning.</p>',
    '<p>Logging strategy, detection as code, cost control at large scale, purple team driven coverage.</p>')}
{grow('Explain what a SIEM does.', 'Run a SIEM lab with your own rule.', 'Run and tune a company SIEM.')}
<h3>How many alerts can one person manage</h3>
<p>An alert that one looks at seriously takes about 15 minutes. In an eight hour shift, with breaks and handover, there are perhaps 25. With three people 75.</p>
<p>If 400 come in, then what happens? Nobody says, &ldquo;We are looking at 75 and ignoring 325.&rdquo; Instead each one gets three minutes. In three minutes one can click on &ldquo;harmless&rdquo;. This is what they do, 400 times. And the real one was there, looked just like the others, and got three minutes.</p>
{f"400 alerts at 15 minutes each are {400*15/60:.0f} hours of work for {3*7} available hours"}
<p>So one begins at the other end. We have 75 places a day. Which 75 are worth it? All the rules that do not find room in them are either improved or switched off, openly and in writing. That is uncomfortable, and it is more honest than the other thing.</p>
<h3>A second example: the radio room in Kasane</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kasane, in the north of Botswana, where the Chobe river flows past, there is a small room with a radio, a map and a kettle. Here the reports of six camps come together. The person in charge is called Kagiso Molefe. For eleven years he was himself out in the bush with the elephants.</p>
<p>When he was still outside, each camp had its own notebook. In one it said, &ldquo;Tyre tracks at the dry river bed, two days old.&rdquo; In the next, &ldquo;Dogs were restless at 23:00.&rdquo; A third had written, &ldquo;Boat without a light.&rdquo; A week later two dead animals were found, without tusks. Then somebody laid the notebooks beside each other. &ldquo;It was all there,&rdquo; says Kagiso. &ldquo;In six different handwritings.&rdquo;</p>
<p>Now everybody reports by radio at six in the morning and six in the evening. In the first weeks it was a muddle. One said &ldquo;at the big tree&rdquo;. There are many big trees. One said &ldquo;yesterday evening&rdquo; and meant Tuesday. So they agreed. First the time, then the field on the map, then what. &ldquo;Twenty-two ten. D7. Car, no light.&rdquo; It sounds like a poem that nobody likes, says Kagiso, but one can lay a ruler on it.</p>
<p>In the beginning he sent out a car at every report. After ten days the drivers were exhausted. It had been tourists who had lost their way, a hippopotamus, once a wedding. Then he drew three circles on the map. If there is one report in a circle, he makes a cross. If there are two on the same night, he calls the camp. With three the car goes out. &ldquo;A car without a light is a car without a light. A car without a light, dogs, and a boat, all of it in D7, that is somebody.&rdquo;</p>
<p>One week in the dry season camp four reported nothing. Not even &ldquo;nothing to report&rdquo;. &ldquo;How nice, a quiet week,&rdquo; said the new man at the radio. Kagiso stood up and took the car himself. The battery of the radio set had been flat for five days. On the way back he said, &ldquo;If somebody says nothing happened, then nothing happened. If nobody says anything, then I do not know.&rdquo;</p>
<p>The old notebooks lie in a crate under the table, all the way back to 2014. Once a year when the rains come, he takes them out. Last year he saw that in four years out of five there had been something in the last week of June. That is when there is a new moon and the river is low. This year at the end of June there was a car at D7 before anybody had reported anything. It was only standing there, with its lights on.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We have a SIEM, so we are monitored.&rdquo; You have a room with a radio. Whether somebody is sitting there, whether all six camps are reporting, whether the crosses are put on the map, and whether a car goes out with the third one, all of this is not in the box that you bought. At Target everything was there, up to the moment at which somebody should have gone out.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Ask the people in your house or on your corridor what they noticed last week. Nothing in particular, simply, &ldquo;Was there anything?&rdquo; You will be surprised at how much comes together, and at how two of the things belong to each other.</p>
<p>Then think about how a rule for your home would have to sound. &ldquo;Doorbell at night, and then the motion light comes on, and then the dog.&rdquo; How often would it have rung in the last year? How often would you have got up? If you can answer this, then you have tuned your first rule.</p>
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
