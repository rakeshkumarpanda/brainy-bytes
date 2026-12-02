# Identity 2.2: endpoint monitoring. Checked against the Microsoft Sysinternals Sysmon documentation (event IDs 1
# process creation, 3 network connection, 7 image loaded, 8 CreateRemoteThread, 10 process access, 11 file create,
# 12 to 14 registry, 22 DNS query, 23 and 26 file delete; install with -accepteula -i and update with -c), the
# community Sysmon configurations sysmon-config by SwiftOnSecurity and sysmon-modular by Olaf Hartong, Sysmon for
# Linux, the osquery documentation (osqueryi, the processes table with its on_disk column, listening_ports,
# startup_items, crontab, scheduled_tasks), Fleet for managing osquery, Velociraptor, Wazuh, Microsoft Defender for
# Endpoint device isolation, the LOLBAS project, NIST guidance on endpoint detection and response, and reporting on
# the 19 July 2024 CrowdStrike Falcon content update (Channel File 291) that Microsoft estimated affected about
# 8.5 million Windows devices. ATT&CK entries T1566.001, T1059.001, T1218, T1547.001 and T1562.001.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-endpoint')
K = Kit()

K.code('proc_tree', r'''
# Rebuild a process tree from Sysmon event 1 records and flag odd parent and child pairs (made up events)
events = [  # (process id, parent id, image)
    (100, 4, "explorer.exe"), (210, 100, "OUTLOOK.EXE"), (322, 210, "WINWORD.EXE"),
    (415, 322, "powershell.exe"), (520, 100, "chrome.exe"), (611, 100, "WINWORD.EXE")]
ODD = {("WINWORD.EXE", "powershell.exe"), ("EXCEL.EXE", "cmd.exe"), ("OUTLOOK.EXE", "mshta.exe")}
name = {pid: img for pid, _, img in events}
children = {}
for pid, ppid, img in events:
    children.setdefault(ppid, []).append(pid)

def show(pid, depth):
    img = name[pid]
    parent = next((name.get(pp) for p, pp, _ in events if p == pid), None)
    flag = "   <- unusual: Office started a script engine" if (parent, img) in ODD else ""
    print("    " * depth + img + flag)
    for ch in children.get(pid, []):
        show(ch, depth + 1)

show(100, 0)
''')

K.code('osquery_sql', r'''
# osquery lets you ask a computer questions in SQL. Here a tiny copy of two of its tables lives in SQLite (made up rows).
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE processes (pid INT, name TEXT, path TEXT, on_disk INT)")
db.execute("CREATE TABLE listening_ports (pid INT, port INT, address TEXT)")
db.executemany("INSERT INTO processes VALUES (?,?,?,?)", [
    (1, "systemd", "/usr/lib/systemd/systemd", 1), (812, "sshd", "/usr/sbin/sshd", 1),
    (944, "nginx", "/usr/sbin/nginx", 1), (1377, "kworkerd", "/tmp/.x/kworkerd", 0)])
db.executemany("INSERT INTO listening_ports VALUES (?,?,?)", [
    (812, 22, "0.0.0.0"), (944, 443, "0.0.0.0"), (1377, 4444, "0.0.0.0")])

print("Programs whose file was deleted after starting:")
for row in db.execute("SELECT pid, name, path FROM processes WHERE on_disk = 0"):
    print("  ", row)
print("Who listens on which port:")
q = "SELECT p.name, l.port, p.path FROM listening_ports l JOIN processes p USING (pid) ORDER BY l.port"
for row in db.execute(q):
    print("  ", row)
''')

K.code('stacking', r'''
# Stacking (least frequency analysis): a program seen on almost every laptop is probably fine, one seen on 1 is worth a look
from collections import Counter

fleet = {
    "PC-01": ["chrome.exe", "teams.exe", "onedrive.exe"], "PC-02": ["chrome.exe", "teams.exe", "onedrive.exe"],
    "PC-03": ["chrome.exe", "teams.exe", "onedrive.exe", "svch0st.exe"], "PC-04": ["chrome.exe", "teams.exe"],
    "PC-05": ["chrome.exe", "teams.exe", "onedrive.exe", "zoom.exe"]}
count = Counter(p for progs in fleet.values() for p in set(progs))
for prog, n in sorted(count.items(), key=lambda kv: kv[1]):
    hosts = [h for h, progs in fleet.items() if prog in progs]
    print(f"{prog:13} on {n} of {len(fleet)} {'-> look closer: ' + ', '.join(hosts) if n == 1 else ''}")
print("Rare is not always bad: zoom.exe may be one person's approved app. svch0st.exe, with a zero, imitates svchost.exe.")
''')

K.code('sysmon_noise', r'''
# A good Sysmon config keeps useful events and drops noise. Count what survives simple rules (made up hourly counts).
counts = {(1, "chrome.exe"): 900, (1, "powershell.exe"): 12, (3, "chrome.exe"): 5200, (3, "powershell.exe"): 4,
          (11, "onedrive.exe"): 3100, (11, "WINWORD.EXE"): 40, (22, "chrome.exe"): 8000, (22, "powershell.exe"): 6}
EXCLUDE = {(3, "chrome.exe"), (11, "onedrive.exe"), (22, "chrome.exe")}   # busy, well known, low value
before = sum(counts.values())
after = sum(n for key, n in counts.items() if key not in EXCLUDE)
print(f"events per hour before: {before}, after: {after}, kept {after / before:.1%}")
print("kept examples:", [k for k in counts if k not in EXCLUDE and k[1] == "powershell.exe"])
''')

K.code('coverage', r'''
# Are all computers actually monitored? Compare the asset list with agents that reported in the last 24 hours (made up)
inventory = {"PC-01", "PC-02", "PC-03", "PC-04", "SRV-DB1", "SRV-WEB1", "SRV-WEB2", "KIOSK-1"}
reporting = {"PC-01", "PC-02", "PC-04", "SRV-DB1", "SRV-WEB1"}
missing = sorted(inventory - reporting)
print(f"coverage: {len(reporting)}/{len(inventory)} = {len(reporting) / len(inventory):.1%}")
print("no recent data from:", missing, "-> check the agent, it may be broken, removed or switched off")
''')

SYSMON_XML = '''<!-- part of a Sysmon config: keep Office starting script engines, drop a noisy updater -->
<Sysmon schemaversion="4.90">
  <EventFiltering>
    <RuleGroup name="" groupRelation="or">
      <ProcessCreate onmatch="include">
        <ParentImage condition="end with">WINWORD.EXE</ParentImage>
        <ParentImage condition="end with">EXCEL.EXE</ParentImage>
      </ProcessCreate>
    </RuleGroup>
    <RuleGroup name="" groupRelation="or">
      <NetworkConnect onmatch="exclude">
        <Image condition="end with">OneDrive.exe</Image>
      </NetworkConnect>
    </RuleGroup>
  </EventFiltering>
</Sysmon>'''

OSQ = '''-- run inside osqueryi on your own lab machine
SELECT name, path, pid FROM processes WHERE on_disk = 0;
SELECT p.name, l.port, l.address FROM listening_ports l JOIN processes p USING (pid);
SELECT name, path, source FROM startup_items;
SELECT * FROM crontab;            -- Linux and macOS scheduled jobs
SELECT name, action FROM scheduled_tasks WHERE enabled = 1;   -- Windows'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why watch the endpoint', f'''
{talk('An endpoint is any computer people or programs use: laptops, desktops, servers and virtual machines. Almost every attack touches one, because that is where programs run. Firewalls and email filters see traffic, but only the endpoint sees which program started which, what files it wrote and where it connected. Endpoint monitoring gathers exactly that. On its own a single event rarely proves anything, but a chain of events, such as an email program opening a document that starts a script that connects to a brand new website, tells a clear story. Endpoint tools also matter for a less obvious reason. On 19 July 2024 a faulty content update for the CrowdStrike Falcon sensor made about 8.5 million Windows computers crash, by Microsoft’s estimate, grounding flights and delaying hospital work. It was not an attack, but it showed how deep these tools run and why updates to them need careful, staged rollouts too.')}
{risk('Without endpoint monitoring, harmful programs can run, persist and spread while nobody sees them, and after an incident there is no record of what happened. Gaps in agent coverage leave blind spots exactly where attackers like to hide.')}
{wwh('Endpoint monitoring records what programs, files, registry keys and network connections do on each computer, and EDR tools add detection and response.',
     'Attacks almost always run code on an endpoint, and the process chain shows intent far better than any single event.',
     'Use Sysmon with a tuned config or an EDR agent everywhere, osquery or Velociraptor to ask questions across the fleet, send data to a SIEM, check coverage daily, and practise isolating a device.')}
{viz('ehedr')}
''', kw=['endpoint', 'endpoint monitoring', 'EDR', 'XDR', 'telemetry', 'process chain', 'CrowdStrike outage', 'July 2024', 'Channel File 291', 'staged rollout'])

K.lesson('sysmon', 'Sysmon: free, detailed Windows telemetry', f'''
{talk('Sysmon, short for System Monitor, is a free Microsoft Sysinternals tool. It runs as a service and writes detailed events to the Windows event log: every process start with its full command line, hash and parent, network connections, DNS queries, file creations, registry changes and more. It does not block anything, it only records. Out of the box it can be very noisy, so start from a well known community configuration such as sysmon-config by SwiftOnSecurity or sysmon-modular by Olaf Hartong, then tune it for your own software. There is also Sysmon for Linux, which writes similar events to syslog.')}
{table(['Sysmon event ID', 'What it records', 'Why defenders care'], [
    ['1', 'Process creation, with command line, hashes and parent', 'The backbone of process trees'],
    ['3', 'Network connection', 'Which program talked to which address'],
    ['7', 'Image (DLL) loaded', 'Unusual libraries loaded into trusted programs'],
    ['8', 'CreateRemoteThread', 'One program starting code inside another'],
    ['10', 'Process access', 'Programs opening others, such as LSASS'],
    ['11', 'File created', 'New files dropped on disk'],
    ['12, 13, 14', 'Registry changes', 'Programs set to start automatically'],
    ['22', 'DNS query', 'Which program asked for which domain'],
    ['23, 26', 'File deleted', 'Files removed, with or without a saved copy']])}
{run('proc_tree')}
{show('A small part of a Sysmon config', SYSMON_XML, {5: 'Rules for process creation, event 1.', 6: 'Always keep processes whose parent is Word.', 11: 'Drop network events from OneDrive, which is busy and well known.'}, 'html')}
{run('sysmon_noise')}
''', kw=['Sysmon', 'Sysinternals', 'event ID 1', 'event ID 3', 'event ID 10', 'event ID 11', 'event ID 22', 'registry events', 'sysmon-config', 'SwiftOnSecurity', 'sysmon-modular', 'Olaf Hartong', 'Sysmon for Linux', 'tuning'])

K.lesson('edr', 'EDR: detection and response on every device', f'''
{talk('Endpoint detection and response tools, or EDR, combine a sensor like Sysmon with detection rules, machine learning and response actions, managed from one console. Examples include Microsoft Defender for Endpoint, CrowdStrike Falcon, SentinelOne, and open source options such as Wazuh. When something suspicious happens, an EDR can raise an alert with the whole process tree attached, kill a process, quarantine a file, or isolate the device, which cuts it off from the network while keeping a link to the security team. Good EDR use is mostly about the people around it: someone must look at the alerts, tune false positives, and practise the response steps before they are needed.')}
{versus('Antivirus, Sysmon and EDR', ['', 'Classic antivirus', 'Sysmon', 'EDR'], [
    ['Main job', 'Block known bad files', 'Record detailed events', 'Detect behaviour and respond'],
    ['Sees process chains', 'Little', 'Yes', 'Yes'],
    ['Can isolate a device', 'No', 'No', 'Yes'],
    ['Cost', 'Often included', 'Free', 'Paid, or open source with more effort']],
    'Many teams use EDR everywhere and add Sysmon where extra detail helps.')}
{steps('Responding to an EDR alert', ['Read the alert with its process tree, user, device and time.',
       'Decide quickly: likely harmful, likely normal, or not sure.',
       'If likely harmful, isolate the device from the EDR console.',
       'Collect evidence: the file, memory if needed, and the timeline.',
       'Reset credentials used on the device and look for the same signs elsewhere.',
       'Rebuild or clean the device, then release isolation and record the lessons.'])}
''', kw=['EDR', 'endpoint detection and response', 'Defender for Endpoint', 'CrowdStrike Falcon', 'SentinelOne', 'Wazuh', 'device isolation', 'quarantine', 'response actions', 'false positives'])

K.lesson('osquery', 'osquery and Velociraptor: asking questions of every computer', f'''
{talk('Sometimes a defender has a question rather than an alert: which laptops have this browser extension, which servers listen on port 4444, which programs start automatically. osquery, an open source tool first built at Facebook, turns the operating system into tables you can query with SQL, on Windows, macOS and Linux. You can try it on one machine with the osqueryi shell, and manage it across a fleet with a tool such as Fleet. Velociraptor is another open source tool that collects artefacts from thousands of endpoints at once, which is especially useful during an investigation.')}
{run('osquery_sql')}
{show('Useful osquery questions', OSQ, {2: 'A running program whose file was deleted is worth a look.', 3: 'Which program listens on which port.', 4: 'Everything set to start automatically.', 6: 'Enabled Windows scheduled tasks.'}, 'sql')}
''', kw=['osquery', 'osqueryi', 'SQL', 'processes table', 'on_disk', 'listening_ports', 'startup_items', 'crontab', 'scheduled_tasks', 'Fleet', 'Velociraptor', 'VQL', 'fleet queries'])

K.lesson('hunt', 'Finding odd things: process chains, rarity and built in tools', f'''
{talk('Three simple ideas find a lot. First, odd parent and child pairs: Word or Excel starting PowerShell, cmd or mshta is rare in honest work. Second, rarity, also called stacking: count how many computers run each program, and look closely at the ones that appear on only one or two, such as a lookalike name like svch0st.exe with a zero. Third, built in tools used in odd ways. Intruders often use programs that come with Windows, a habit called living off the land, so defenders keep an eye on how those tools are used. The LOLBAS project lists these Windows binaries and the detections that help, and GTFOBins does the same for Linux.')}
{run('stacking')}
{detect('Endpoint signals', [
    ['Office program starting a script engine', 'Sysmon 1, EDR', 'Check the document and the email it came from'],
    ['Program running from a temp or download folder', 'Sysmon 1, osquery', 'Check the file hash and its source'],
    ['New autostart entry', 'Sysmon 12 and 13, osquery startup_items', 'Confirm it is expected software'],
    ['Program seen on only one or two computers', 'Stacking in the SIEM or osquery', 'Investigate the rare ones'],
    ['Running program whose file was deleted', 'osquery processes on_disk = 0', 'Collect memory and investigate'],
    ['EDR or Sysmon stopped or removed', 'Agent health, coverage report', 'Treat as high priority']])}
{attck([
    ['Phishing attachment (T1566.001)', 'Detect: Office parent and child chains.'],
    ['PowerShell (T1059.001)', 'Detect: Sysmon 1 command lines, script block logging.'],
    ['System binary proxy execution (T1218)', 'Detect: unusual use of built in tools, LOLBAS guidance.'],
    ['Registry run keys and startup folder (T1547.001)', 'Detect: Sysmon 12 to 14, startup_items.'],
    ['Impair defenses: disable or modify tools (T1562.001)', 'Detect: agent health and coverage checks.']])}
''', kw=['threat hunting', 'parent child', 'stacking', 'least frequency analysis', 'living off the land', 'LOLBAS', 'GTFOBins', 'lookalike names', 'T1566.001', 'T1059.001', 'T1218', 'T1547.001', 'T1562.001'])

K.lesson('coverage', 'Coverage and health: the boring part that matters most', f'''
{talk('A sensor only helps on computers where it is installed and working. Compare your asset list with the agents that reported recently every day, and chase every gap. Watch for agents that stop sending data, because a broken agent and an agent switched off by an intruder look the same at first. Turn on tamper protection where your EDR supports it. Roll out updates to agents and their rules in rings, as with Windows patches, so a bad update reaches a few computers before it reaches all of them, which is the main lesson of the July 2024 outage. Keep enough log storage to look back weeks or months, because many intrusions are found long after they began.')}
{run('coverage')}
{steps('Keeping endpoint monitoring healthy', ['Compare inventory with reporting agents every day.',
       'Alert when an agent stops reporting for more than a set time.',
       'Turn on tamper protection.',
       'Update agents and rules in rings: test, pilot, broad.',
       'Keep enough retention to investigate older events.'])}
''', kw=['coverage', 'agent health', 'tamper protection', 'staged rollout', 'update rings', 'retention', 'asset inventory', 'blind spots'])

K.lesson('setup', 'Setting it up: Sysmon and osquery in a lab', f'''
{setup('Endpoint telemetry on your lab machines', [
    ['Get Sysmon', 'Download Sysmon from Microsoft Sysinternals and a config such as sysmonconfig-export.xml from the sysmon-config project.'],
    ['Install it', 'As administrator: <code>sysmon64.exe -accepteula -i sysmonconfig-export.xml</code>'],
    ['Read the events', 'Event Viewer, Applications and Services Logs, Microsoft, Windows, Sysmon, Operational. Or PowerShell: <code>Get-WinEvent -LogName Microsoft-Windows-Sysmon/Operational -MaxEvents 20</code>'],
    ['Update the config later', '<code>sysmon64.exe -c newconfig.xml</code>'],
    ['Install osquery', 'Download the package for your system from osquery.io, then start the shell with <code>osqueryi</code>.'],
    ['Ask a question', 'Inside osqueryi: <code>SELECT name, path FROM processes LIMIT 10;</code>'],
    ['Central view (optional)', 'Install Wazuh with its quick start guide and enrol your lab machines, to see their events in one place.']])}
{lab('On your own lab Windows machine with Sysmon installed: open Word, then open PowerShell from the Start menu, and find both Sysmon event 1 records. Compare the ParentImage fields. Then run the osquery questions from this chapter and note anything you did not expect.')}
''', kw=['setup', 'Sysmon install', 'sysmon64', 'accepteula', 'Get-WinEvent', 'osquery install', 'osqueryi', 'Wazuh', 'lab'])

K.lesson('teams', 'Red, Blue and Purple on endpoints', f'''
{teams('With written permission, runs agreed, harmless simulations of common techniques and records exactly what was done and when, so defenders can compare it with what the sensors saw.',
       'Deploys and tunes Sysmon or EDR everywhere, watches coverage and agent health, triages alerts, isolates devices and hunts with osquery and stacking.',
       'Uses open test libraries such as Atomic Red Team in a lab to run one technique at a time, checks which events and alerts appear, and writes or tunes rules where nothing fired.')}
''', kw=['red team', 'blue team', 'purple team', 'Atomic Red Team', 'detection testing'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that antivirus alone is not enough. A student installs Sysmon and reads process trees. A professional runs EDR across a company, tunes it and responds to alerts. An expert designs detection coverage, measures it against ATT&CK and builds hunts that find what rules miss.')}
{ladder(
    '<p>Keep antivirus and updates on, know what EDR is.</p>',
    '<p>Sysmon with a community config, Event Viewer, osqueryi, process trees.</p>',
    '<p>EDR everywhere, isolation drills, coverage reports, osquery or Velociraptor across the fleet, stacking hunts.</p>',
    '<p>Detection engineering mapped to ATT&CK, staged rule rollouts, purple team testing of every important technique.</p>')}
{grow('Explain what endpoint monitoring sees.', 'Install and read Sysmon and osquery.', 'Run endpoint detection and response for a company.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: attacks run on endpoints, and process chains show intent. The July 2024 CrowdStrike outage shows these tools also need staged updates.',
    '<b>Sysmon</b>: events 1, 3, 7, 8, 10, 11, 12 to 14, 22, 23 and 26. Start from sysmon-config or sysmon-modular and tune.',
    '<b>EDR</b>: detection plus response: kill, quarantine, isolate. People and practice make it work.',
    '<b>osquery and Velociraptor</b>: ask SQL style questions of every computer, such as on_disk = 0 or listening ports.',
    '<b>Hunting</b>: odd parent and child pairs, rarity stacking, built in tools used oddly (LOLBAS, GTFOBins).',
    '<b>Coverage</b>: inventory versus reporting agents daily, tamper protection, rings for updates, long enough retention.'],
    'Identity 2.3: malware defence.')}
{files('Two tasks: a parent and child checker and a coverage gap finder.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is an endpoint?', ['A firewall', 'Any computer such as a laptop, desktop, server or virtual machine', 'A cable', 'A website'], 1, 'Where programs run.', 'Most attacks touch one.')
K.quiz('e', 'Does Sysmon block harmful programs?', ['Yes', 'No, it only records detailed events', 'Only on Linux', 'Only at night'], 1, 'Monitor.', 'Blocking is for antivirus, EDR or app control.')
K.quiz('e', 'What does isolating a device do?', ['Deletes it', 'Cuts it off from the network while the security team can still reach it', 'Turns it off', 'Speeds it up'], 1, 'Contain.', 'Stops spread during investigation.')
K.quiz('e', 'Which Sysmon event records a process starting?', ['1', '3', '11', '22'], 0, 'The first one.', 'It includes the parent and command line.')
K.quiz('m', 'Which Sysmon event records DNS queries?', ['3', '10', '22', '7'], 2, 'Domain names.', 'It ties each lookup to a program.')
K.quiz('m', 'Why is Word starting PowerShell suspicious?', ['Word is slow', 'Office programs rarely start script engines in normal work', 'PowerShell is always bad', 'It is never logged'], 1, 'Parent and child.', 'Context decides, but this pair is a classic warning.')
K.quiz('m', 'What does osquery let you do?', ['Edit photos', 'Ask questions about computers using SQL', 'Send email', 'Block ports'], 1, 'SQL tables.', 'processes, listening_ports and many more.')
K.quiz('m', 'What is stacking?', ['Piling laptops', 'Counting how many computers run each thing and looking at the rare ones', 'A backup method', 'A firewall rule'], 1, 'Least frequency.', 'Rare programs deserve a look.')
K.quiz('m', 'Why start from a community Sysmon config?', ['It is required', 'The default is noisy and the community configs are tuned and documented', 'It is faster to type', 'It disables logging'], 1, 'Tuning.', 'Then adapt it for your own software.')
K.quiz('h', 'An agent stops reporting. What should you assume until checked?', ['Nothing happened', 'It could be broken or switched off by an intruder', 'The laptop is new', 'The SIEM is full'], 1, 'Treat as important.', 'Coverage gaps are blind spots.')
K.quiz('h', 'What does on_disk = 0 in osquery’s processes table suggest?', ['The program is fine', 'The program is running but its file is gone from disk', 'The disk is full', 'It is a service'], 1, 'Deleted file.', 'A common trick worth checking.')
K.quiz('h', 'What is the LOLBAS project?', ['A game', 'A list of built in Windows programs that can be misused, with detection advice', 'An antivirus', 'A firewall'], 1, 'Living off the land.', 'GTFOBins is the Linux equivalent.')
K.quiz('x', 'What was the main lesson of the July 2024 CrowdStrike outage for defenders?', ['Remove all EDR', 'Even security tool updates need staged rollouts and recovery plans', 'Use only Linux', 'Turn off updates'], 1, 'Rings.', 'About 8.5 million Windows devices crashed by Microsoft’s estimate.')
K.quiz('x', 'Which open source tool collects artefacts from thousands of endpoints during an investigation?', ['Velociraptor', 'Paint', 'Excel', 'curl'], 0, 'Fast bird.', 'It uses its own query language, VQL.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '8 computers are in the inventory and 5 report. What percent coverage?', '62.5', '5 / 8.', ['Reporting: 5.', '/ 8 = 0.625.', eq('62.5%')], check=62.5)
K.calc('e', 'A Sysmon config cuts 17,262 events per hour to 962. How many were dropped?', '16300', '17,262 &minus; 962.', ['Before: 17,262.', 'After: 962.', eq('16,300 dropped')], check=17262 - 962)
K.calc('e', 'An EDR isolates a device 40 seconds after an alert. A person would take 25 minutes. How many seconds faster is the EDR?', '1460', '25 &times; 60 &minus; 40.', ['25 minutes = 1,500 seconds.', 'Minus 40.', eq('1,460 seconds faster')], check=1460)
K.calc('m', 'Each laptop sends 2 MB of Sysmon data a day. How many GB per day for 5,000 laptops? (1 GB = 1,000 MB)', '10', '2 &times; 5,000 / 1,000.', ['MB per day: 10,000.', '/ 1,000.', eq('10 GB per day')], check=10)
K.calc('m', 'Keeping 90 days of that 10 GB per day needs how many GB?', '900', '10 &times; 90.', ['Per day: 10.', 'Days: 90.', eq('900 GB')], check=900)
K.calc('m', 'A program appears on 3 of 1,200 laptops. What percent is that?', '0.25', '3 / 1,200.', ['3 / 1,200 = 0.0025.', '&times; 100.', eq('0.25%')], check=0.25)
K.calc('h', 'An agent update goes to rings of 1%, 10% and then everyone. With 8,500,000 devices, how many are in the first ring?', '85000', '1% of 8,500,000.', ['8,500,000 &times; 0.01.', 'One percent.', eq('85,000 devices')], check=85000)
K.calc('h', 'Alerts: 400 a day, 90% false positives. After tuning, false positives fall to 50% and true alerts stay the same. How many alerts a day now?', '80', 'True alerts stay 40.', ['True alerts: 10% of 400 = 40.', 'After tuning 40 is half the total.', eq('40 / 0.5 = 80 alerts')], check=80)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('oddpairs', 'e', 'A parent and child checker',
         '<p>Write <code>odd(events)</code>. events is a list of (parent_image, child_image) pairs. Return the list of pairs, in order, where the parent is one of <code>WINWORD.EXE</code>, <code>EXCEL.EXE</code> or <code>POWERPNT.EXE</code> and the child is one of <code>powershell.exe</code>, <code>cmd.exe</code>, <code>wscript.exe</code> or <code>mshta.exe</code>. Compare without caring about upper or lower case.</p>',
         '''
def odd(events):
    # your code here
    pass
''', [('odd([("WINWORD.EXE", "powershell.exe"), ("explorer.exe", "cmd.exe")])', [('WINWORD.EXE', 'powershell.exe')]),
      ('odd([("excel.exe", "CMD.EXE")])', [('excel.exe', 'CMD.EXE')]),
      ('odd([("chrome.exe", "chrome.exe")])', [])],
         '''
OFFICE = {"winword.exe", "excel.exe", "powerpnt.exe"}
SCRIPT = {"powershell.exe", "cmd.exe", "wscript.exe", "mshta.exe"}

def odd(events):
    return [(p, c) for p, c in events if p.lower() in OFFICE and c.lower() in SCRIPT]
''', 'Lower case both names, then check membership in two sets.', '<p>Many EDR and Sigma rules start from exactly this check.</p>')
K.assign('gapsfind', 'm', 'A coverage gap finder',
         '<p>Write <code>gaps(inventory, last_seen, now, max_hours)</code>. inventory is a list of host names. last_seen maps host names to the hour (an int) each last reported. Return a sorted list of hosts that never reported or whose last report is more than max_hours before now.</p>',
         '''
def gaps(inventory, last_seen, now, max_hours):
    # your code here
    pass
''', [('gaps(["a", "b", "c"], {"a": 100, "b": 70}, 100, 24)', ['b', 'c']),
      ('gaps(["a"], {"a": 90}, 100, 24)', []),
      ('gaps([], {}, 5, 1)', [])],
         '''
def gaps(inventory, last_seen, now, max_hours):
    return sorted(h for h in inventory if h not in last_seen or now - last_seen[h] > max_hours)
''', 'A host is a gap if it is missing from last_seen or too old.', '<p>Daily coverage reports are one of the simplest, most valuable SOC checks.</p>')

K.must('Why', 'Attacks run on endpoints, process chains show intent. July 2024 CrowdStrike content update crashed about 8.5 million Windows devices, so stage updates.')
K.must('Sysmon', 'Free Sysinternals tool. Events 1 process, 3 network, 7 image, 8 remote thread, 10 process access, 11 file, 12 to 14 registry, 22 DNS. Start from sysmon-config or sysmon-modular.')
K.must('EDR', 'Sensor plus detection plus response: kill, quarantine, isolate. Practise response steps.')
K.must('osquery and hunting', 'SQL over the OS: processes on_disk = 0, listening_ports, startup_items. Stacking, odd parent and child pairs, LOLBAS and GTFOBins.')
K.must('Coverage', 'Inventory versus reporting agents daily, tamper protection, update rings, enough retention.')

T = K.topic(
    slug='eh-endpoint', topic='eh-endpoint', step=(2, 'Directories and endpoints', 'eh-i2', 'Defending Active Directory and Entra ID, watching endpoints with Sysmon, EDR and osquery, and stopping malware.', 'Identity and endpoint defence'),
    title='Endpoint monitoring: Sysmon, EDR, osquery and hunting on laptops and servers', short='Endpoint monitoring', badge='2.2', minutes=85,
    lead='How defenders see what happens on every computer: Sysmon events and configs, EDR detection and isolation, osquery and Velociraptor questions, process chains, rarity hunting, built in tools, and keeping coverage healthy.',
    desc='endpoint monitoring, Sysmon, EDR, XDR, osquery, Velociraptor, Wazuh, process tree, parent child, stacking, LOLBAS, GTFOBins, device isolation, coverage, tamper protection, CrowdStrike outage July 2024, Sysmon event 1, Sysmon event 22',
    summary='Why endpoints matter, Sysmon, EDR, osquery and Velociraptor, hunting ideas, coverage and health, setup steps and team roles.',
    keywords=['Sysmon', 'EDR', 'osquery', 'process tree', 'device isolation', 'coverage'],
    recap='<p>Record process chains with Sysmon or EDR everywhere, ask questions with osquery, hunt for odd pairs and rare programs, practise isolation, and check coverage every day.</p>',
    added='2026-12-02')
