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
<h3>Four things that are not suspicious</h3>
<p>A man buys a ladder. Many people do. A man is standing in a street at midnight. That may be. A man is wearing gloves. It is winter. A man goes into a house through a window on the first floor. Hm.</p>
<p>Each of the four things has a harmless explanation, even the last one, if he has locked himself out. But if it is the same man, in this order, on one evening, then nobody thinks of a harmless explanation any more. It is not the individual things that tell the story but the chain.</p>
<p>An endpoint is every computer on which somebody works or on which something is running. It is there that programs start, open files and call other programs. If somebody writes this down, then one has the chain.</p>
{risk('Without endpoint monitoring, harmful programs can run, persist and spread while nobody sees them, and after an incident there is no record of what happened. Gaps in agent coverage leave blind spots exactly where attackers like to hide.')}
{wwh('Endpoint monitoring records what programs, files, registry keys and network connections do on each computer, and EDR tools add detection and response.',
     'Attacks almost always run code on an endpoint, and the process chain shows intent far better than any single event.',
     'Use Sysmon with a tuned config or an EDR agent everywhere, osquery or Velociraptor to ask questions across the fleet, send data to a SIEM, check coverage daily, and practise isolating a device.')}
<h3>The day on which the watchman stumbled</h3>
<p>This writing down has a price, and one should know it. Such tools sit very deep inside the system. On 19 July 2024 one of the large manufacturers, CrowdStrike, sent out a faulty file. Around 8.5 million computers crashed and did not come up again. Aeroplanes stayed on the ground, operations were postponed. Nobody had attacked anybody. The watchman had stumbled and had taken half of the building with him.</p>
<p>This is not an argument against watchmen. It is an argument for not letting all of them change their shoes on the same morning. In the lesson about coverage it comes up again.</p>
{viz('ehedr')}
<h3>Invoice.docm</h3>
<p>In the animation somebody opens an attachment. The mail program starts Word, all right. Word starts PowerShell, and with a hidden window at that! Then something looks up a name that nobody has ever seen before, and connects to it. In the third step you prick up your ears, in the fifth you get up.</p>
<p>Now take the script by the IT department. There PowerShell appears as well, the same program. But it was started by the management software, it is signed, and there is a ticket for it. Green. So the program is not the clue. The clue is who called it and what it did next. And if you set the response to automatic isolation, then the laptop is cut off from the network before anybody has found their glasses.</p>
''', kw=['endpoint', 'endpoint monitoring', 'EDR', 'XDR', 'telemetry', 'process chain', 'CrowdStrike outage', 'July 2024', 'Channel File 291', 'staged rollout'])

K.lesson('sysmon', 'Sysmon: free, detailed Windows telemetry', f'''
<h3>The diary with every trifle</h3>
<p>There is a small free program by Microsoft called Sysmon. It prevents nothing. It only writes. &ldquo;14:02:11, Word started PowerShell, with this command, by this user.&rdquo;</p>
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
<h3>Numbers with a meaning</h3>
<p>You do not have to learn the table by heart. Two are enough for the beginning. Number 1, a program was started, by whom and with which command. It is the backbone of everything. And number 3, a program has connected to somewhere. With 1 and 3 you can already tell most stories.</p>
<p>Number 10 you know from the chapter on credentials. If a program looks into the memory of another one, in particular into that of LSASS, then somebody would like to have the keys.</p>
{run('proc_tree')}
<h3>The family tree</h3>
<p>The indented lines are a family tree. At the top is <code>explorer.exe</code>, that is the desktop. From it the person opened the mail, Chrome and once Word. This Word is the harmless one below. The other Word is a child of Outlook, that means that it came out of an email. And its child is PowerShell.</p>
<p>So Word appears twice, once good and once bad, and the only difference is the parents. A list without the family relationships would say, &ldquo;Word, Word, Chrome, PowerShell.&rdquo; One would see nothing.</p>
{show('A small part of a Sysmon config', SYSMON_XML, {5: 'Rules for process creation, event 1.', 6: 'Always keep processes whose parent is Word.', 11: 'Drop network events from OneDrive, which is busy and well known.'}, 'html')}
{run('sysmon_noise')}
<h3>17,000 lines per hour</h3>
<p>If one switches everything on, then one single computer writes 17,262 entries per hour. After sorting out what is known and boring, 962 are left, that is 5.6 percent. And the three examples of PowerShell are still in it.</p>
<p>This sorting out is the actual art. If you leave out too little, then nobody will read it and the storage will cost a fortune. If you leave out too much, then precisely the line that you need is missing. Take one of the well known ready made configurations and throw out what is loud in your own company. In the show box this is OneDrive, which talks to the network all day long.</p>
''', kw=['Sysmon', 'Sysinternals', 'event ID 1', 'event ID 3', 'event ID 10', 'event ID 11', 'event ID 22', 'registry events', 'sysmon-config', 'SwiftOnSecurity', 'sysmon-modular', 'Olaf Hartong', 'Sysmon for Linux', 'tuning'])

K.lesson('edr', 'EDR: detection and response on every device', f'''
<h3>The diary that can call for help</h3>
<p>Sysmon writes. Classic antivirus programs know the faces of well known criminals. An EDR is both, and in addition it has hands. It recognises a story while it is happening, reports it with the entire family tree, and can intervene.</p>
{versus('Antivirus, Sysmon and EDR', ['', 'Classic antivirus', 'Sysmon', 'EDR'], [
    ['Main job', 'Block known bad files', 'Record detailed events', 'Detect behaviour and respond'],
    ['Sees process chains', 'Little', 'Yes', 'Yes'],
    ['Can isolate a device', 'No', 'No', 'Yes'],
    ['Cost', 'Often included', 'Free', 'Paid, or open source with more effort']],
    'Many teams use EDR everywhere and add Sysmon where extra detail helps.')}
<h3>The sick room</h3>
<p>The most important movement is isolating. In a school a child has a rash. Before one knows what it is, it goes to the sick room. One does not send it home on the bus, and one does not close the school either. Somebody stays with it, talks to it and looks at it.</p>
<p>An isolated laptop no longer reaches anything, only the security team still reaches it. If it turns out that it was only nettles, then after ten minutes it is out again. This is why one can decide quickly. An action that one can take back does not need any certainty, only a well founded suspicion.</p>
{steps('Responding to an EDR alert', ['Read the alert with its process tree, user, device and time.',
       'Decide quickly: likely harmful, likely normal, or not sure.',
       'If likely harmful, isolate the device from the EDR console.',
       'Collect evidence: the file, memory if needed, and the timeline.',
       'Reset credentials used on the device and look for the same signs elsewhere.',
       'Rebuild or clean the device, then release isolation and record the lessons.'])}
<h3>The seconds and the days</h3>
<p>The first three steps are supposed to take minutes. The last three may take days. Many people do it the other way round. They look for certainty for two hours, collect, discuss, and in the meantime the thing goes on. And then at the end they are tired and simply put the laptop back into operation, without having exchanged the passwords that were used on it.</p>
<p>If you remember only one thing: isolate first, then think. And with step five always look whether there is the same thing somewhere else. It very rarely happens to only one.</p>
''', kw=['EDR', 'endpoint detection and response', 'Defender for Endpoint', 'CrowdStrike Falcon', 'SentinelOne', 'Wazuh', 'device isolation', 'quarantine', 'response actions', 'false positives'])

K.lesson('osquery', 'osquery and Velociraptor: asking questions of every computer', f'''
<h3>Asking everybody at once</h3>
<p>In a large school the headmistress wants to know who has a peanut allergy. She can go from class to class. Or she has one form that everybody fills in at the same time, and after five minutes she has the list.</p>
<p><code>osquery</code> turns each computer into a set of tables. One table with running programs, one with open doors, one with what starts by itself. And then one asks in SQL, on one or on 5,000.</p>
{run('osquery_sql')}
<h3>The program without a file</h3>
<p>First question: which running programs no longer have a file? One: <code>kworkerd</code>, from <code>/tmp/.x/kworkerd</code>. It was started, and after that the file was deleted. Why would an honest program do this? It is like somebody who comes into a building and burns their visitor&rsquo;s pass.</p>
<p>Second question: who is listening at which door? SSH at 22, the web server at 443, everything as expected. And <code>kworkerd</code> at 4444. There it is again. In Linux there really are things called <code>kworker</code>, belonging to the kernel, and every administrator has seen them a thousand times. With a d at the end nobody looks twice. This is why the name was chosen.</p>
<p>Two harmless questions, and the same name turns up in both. This is a hit.</p>
{show('Useful osquery questions', OSQ, {2: 'A running program whose file was deleted is worth a look.', 3: 'Which program listens on which port.', 4: 'Everything set to start automatically.', 6: 'Enabled Windows scheduled tasks.'}, 'sql')}
<h3>Questions for a quiet Friday</h3>
<p>These four sentences are worth asking regularly, and not only when there is a fire. In particular the third one, what starts by itself? Whoever wants to stay has to survive a restart, and so they must have entered themselves somewhere. The first time you will find a lot of old printer software. After that you know your normal, and the next time you only look at what is new.</p>
''', kw=['osquery', 'osqueryi', 'SQL', 'processes table', 'on_disk', 'listening_ports', 'startup_items', 'crontab', 'scheduled_tasks', 'Fleet', 'Velociraptor', 'VQL', 'fleet queries'])

K.lesson('hunt', 'Finding odd things: process chains, rarity and built in tools', f'''
<h3>The rare one in the crowd</h3>
<p>A teacher knows that in a class of 30 there are 28 with a blue exercise book and two with a green one. She does not know what is wrong with the green ones. Perhaps nothing. But if she only has time to look at two exercise books, then she takes these.</p>
{run('stacking')}
<h3>One of five</h3>
<p><code>chrome.exe</code> is on all five computers, boring. <code>zoom.exe</code> on one single one. <code>svch0st.exe</code> as well on one single one. Read the name slowly. In the middle there is a zero and not an o. The genuine one, with the o, runs on every Windows, usually many times over. In a long list the eye reads what it expects.</p>
<p>And Zoom? It probably belongs to somebody who has a customer who insists on it. Rare is not bad. Rare is only the place at which one begins to look. This procedure is called stacking, and it needs no list of bad programs, only a count.</p>
{detect('Endpoint signals', [
    ['Office program starting a script engine', 'Sysmon 1, EDR', 'Check the document and the email it came from'],
    ['Program running from a temp or download folder', 'Sysmon 1, osquery', 'Check the file hash and its source'],
    ['New autostart entry', 'Sysmon 12 and 13, osquery startup_items', 'Confirm it is expected software'],
    ['Program seen on only one or two computers', 'Stacking in the SIEM or osquery', 'Investigate the rare ones'],
    ['Running program whose file was deleted', 'osquery processes on_disk = 0', 'Collect memory and investigate'],
    ['EDR or Sysmon stopped or removed', 'Agent health, coverage report', 'Treat as high priority']])}
<h3>With what is in the house</h3>
<p>Many intruders bring hardly anything with them. In every Windows there are dozens of tools with which one can download, start and copy things. Why bring a crowbar if there is a tool cupboard in the hall? This is called living off the land. A list of forbidden programs does not help against it, since you cannot forbid Windows.</p>
<p>But a hammer in the hand of the carpenter at ten in the morning looks different from a hammer in the hand of the accountant at three at night. So here too one looks at who, when, from where, and what happened then. There are two public collections of such tools and of how one recognises unusual use, LOLBAS for Windows and GTFOBins for Linux.</p>
{attck([
    ['Phishing attachment (T1566.001)', 'Detect: Office parent and child chains.'],
    ['PowerShell (T1059.001)', 'Detect: Sysmon 1 command lines, script block logging.'],
    ['System binary proxy execution (T1218)', 'Detect: unusual use of built in tools, LOLBAS guidance.'],
    ['Registry run keys and startup folder (T1547.001)', 'Detect: Sysmon 12 to 14, startup_items.'],
    ['Impair defenses: disable or modify tools (T1562.001)', 'Detect: agent health and coverage checks.']])}
''', kw=['threat hunting', 'parent child', 'stacking', 'least frequency analysis', 'living off the land', 'LOLBAS', 'GTFOBins', 'lookalike names', 'T1566.001', 'T1059.001', 'T1218', 'T1547.001', 'T1562.001'])

K.lesson('coverage', 'Coverage and health: the boring part that matters most', f'''
<h3>The camera that is not there</h3>
<p>A supermarket has eight entrances and cameras at five of them. The security chief is pleased with the picture quality. A thief is pleased about the other three.</p>
{run('coverage')}
<h3>62.5 percent</h3>
<p>Eight computers on the list, five report regularly. Three do not: <code>KIOSK-1</code>, <code>PC-03</code> and <code>SRV-WEB2</code>. A kiosk in the entrance hall and a web server, of all things! Those are the ones that strangers can get at most easily.</p>
<p>And <code>PC-03</code>, have you noticed? In the last lesson this was the computer with <code>svch0st.exe</code>, the one with the zero. Now it no longer reports. Perhaps somebody has gone on holiday. Or somebody has closed the eyes of the watchman. From here one cannot tell the two apart. So one goes there.</p>
{steps('Keeping endpoint monitoring healthy', ['Compare inventory with reporting agents every day.',
       'Alert when an agent stops reporting for more than a set time.',
       'Turn on tamper protection.',
       'Update agents and rules in rings: test, pilot, broad.',
       'Keep enough retention to investigate older events.'])}
<h3>In rings, always</h3>
<p>The fourth step is the lesson from July 2024. Even the best manufacturer sends out something faulty one day. If on that day all the computers fetch it at the same minute, then all are gone. If first ten get it, then a hundred, and only after a day the rest, then ten are gone.</p>
<p>Somebody will object, &ldquo;But then we are protected a day later!&rdquo; That is true, by one day, against something quite new. One has to weigh up the two things. For most companies one day later is the better choice, and for a hospital in any case.</p>
''', kw=['coverage', 'agent health', 'tamper protection', 'staged rollout', 'update rings', 'retention', 'asset inventory', 'blind spots'])

K.lesson('setup', 'Setting it up: Sysmon and osquery in a lab', f'''
<h3>Two tools for the laboratory</h3>
<p>Both are free and installed within a quarter of an hour. Sysmon for writing and osquery for asking.</p>
{setup('Endpoint telemetry on your lab machines', [
    ['Get Sysmon', 'Download Sysmon from Microsoft Sysinternals and a config such as sysmonconfig-export.xml from the sysmon-config project.'],
    ['Install it', 'As administrator: <code>sysmon64.exe -accepteula -i sysmonconfig-export.xml</code>'],
    ['Read the events', 'Event Viewer, Applications and Services Logs, Microsoft, Windows, Sysmon, Operational. Or PowerShell: <code>Get-WinEvent -LogName Microsoft-Windows-Sysmon/Operational -MaxEvents 20</code>'],
    ['Update the config later', '<code>sysmon64.exe -c newconfig.xml</code>'],
    ['Install osquery', 'Download the package for your system from osquery.io, then start the shell with <code>osqueryi</code>.'],
    ['Ask a question', 'Inside osqueryi: <code>SELECT name, path FROM processes LIMIT 10;</code>'],
    ['Central view (optional)', 'Install Wazuh with its quick start guide and enrol your lab machines, to see their events in one place.']])}
{lab('On your own lab Windows machine with Sysmon installed: open Word, then open PowerShell from the Start menu, and find both Sysmon event 1 records. Compare the ParentImage fields. Then run the osquery questions from this chapter and note anything you did not expect.')}
<h3>What one learns by it</h3>
<p>The exercise with Word and PowerShell takes five minutes and changes one&rsquo;s view. You start PowerShell from the start menu, harmless. In the entry there is as the parent <code>explorer.exe</code>. Then you know what the good case looks like. If one day you see <code>WINWORD.EXE</code> there, then you do not have to look anything up.</p>
<p>After that let osquery show you what starts by itself on your own computer. Most people find three programs which they had thought they had removed years ago.</p>
''', kw=['setup', 'Sysmon install', 'sysmon64', 'accepteula', 'Get-WinEvent', 'osquery install', 'osqueryi', 'Wazuh', 'lab'])

K.lesson('teams', 'Red, Blue and Purple on endpoints', f'''
<h3>One technique per morning</h3>
{teams('With written permission, runs agreed, harmless simulations of common techniques and records exactly what was done and when, so defenders can compare it with what the sensors saw.',
       'Deploys and tunes Sysmon or EDR everywhere, watches coverage and agent health, triages alerts, isolates devices and hunts with osquery and stacking.',
       'Uses open test libraries such as Atomic Red Team in a lab to run one technique at a time, checks which events and alerts appear, and writes or tunes rules where nothing fired.')}
<p>There is a collection of small, harmless exercises, Atomic Red Team. Each imitates one single movement. &ldquo;Create an entry that starts at the next restart.&rdquo; One runs one of them in the laboratory, notes the time, and looks at three things. Is it in the diary? Did an alert come? Did somebody understand what it meant?</p>
<p>The three answers lead to three different kinds of work. If it is not in the diary, then something is missing in the configuration. If it is in it but nobody was alerted, then a rule is missing. If there was an alert and nobody understood it, then a sentence is missing that says what it means and what one does now. This last one is the most frequent, and it costs nothing except the will to write in an understandable way.</p>
<p>After 50 mornings you have 50 lines with a green or a red dot. This is the most honest map of a company&rsquo;s defence that there is.</p>
''', kw=['red team', 'blue team', 'purple team', 'Atomic Red Team', 'detection testing'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Keep antivirus and updates on, know what EDR is.</p>',
    '<p>Sysmon with a community config, Event Viewer, osqueryi, process trees.</p>',
    '<p>EDR everywhere, isolation drills, coverage reports, osquery or Velociraptor across the fleet, stacking hunts.</p>',
    '<p>Detection engineering mapped to ATT&CK, staged rule rollouts, purple team testing of every important technique.</p>')}
{grow('Explain what endpoint monitoring sees.', 'Install and read Sysmon and osquery.', 'Run endpoint detection and response for a company.')}
<h3>Minutes and computers</h3>
<p>Somebody has got into one laptop. In a poorly divided network let us say that they reach one more every 15 minutes. If the alert is only read the next morning after 14 hours, then these are 56 computers. If somebody is awake and isolates after 40 minutes, then two or three. If the computer isolates itself after 30 seconds, then one.</p>
<p>Cleaning up costs perhaps four hours per computer.</p>
{f"Next morning: {14*4*4} hours of cleaning up. After 40 minutes: {3*4} hours. At once: 4 hours"}
<p>This is why everybody in this field talks so much about time to detect and time to respond. One cannot prevent the first laptop for ever. But whether there are one or 56 is something that one decides beforehand, with a switch and with a person who may press it without having to ask anybody.</p>
<h3>A second example: the night train to Lào Cai</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every evening a night train leaves Hanoi for the mountains, to Lào Cai. In carriage 5 the attendant is Phạm Thị Hoa. 28 beds, eight hours, one small seat at the end of the corridor with a lamp and a notebook.</p>
<p>In the notebook there stands who got on where, who has which bed, and what happens. Not everything. In her first month she wrote down everything. &ldquo;Bed 12 to the toilet. Bed 7 to the toilet. Bed 12 back.&rdquo; After a week she had a full notebook and could no longer find anything in it. Now she writes down what does not happen every night.</p>
<p>&ldquo;I do not look at people,&rdquo; she says. &ldquo;I look at what comes after what.&rdquo; Somebody stands in the corridor, that is normal, the beds are short. Somebody stands in the corridor at two, without shoes. Normal. Somebody stands in the corridor at two, with shoes on, a jacket and an empty bag, although the train does not stop until four. She goes over and asks whether everything is all right. She has done this perhaps 30 times. 26 times it was somebody who could not sleep and was already looking forward to their grandmother.</p>
<p>In one compartment there was once a man who showed a ticket for bed 21. Everything was right, name, date, stamp. Only that in the list from Hanoi bed 21 was a woman. He had got the ticket from her, he said. There was no woman. Hoa asked him to sit down with her at the small lamp until the next station. She was very friendly and gave him tea. He could not go anywhere else in the train, and that was the point. At Yên Bái the woman was found on the platform, she had got off to buy something and had missed the train. So he really had found the ticket on the floor. &ldquo;Then he got his tea for nothing,&rdquo; says Hoa. &ldquo;That is cheaper than the other thing.&rdquo;</p>
<p>There are twelve carriages, and each has an attendant who has a radio. Each half hour everybody says one word, &ldquo;Here.&rdquo; If somebody does not say it, then the next one goes and looks. One night carriage 9 said nothing. The colleague had fallen asleep. Nothing had happened. But for one and a half hours nobody in the entire train had known what was going on in carriage 9, and on this everybody agreed that it would have been the best place for somebody who had something in mind.</p>
<p>When there were new radios, the boss wanted to hand them out to all twelve on one evening. &ldquo;Two,&rdquo; said Hoa. &ldquo;First two.&rdquo; On the first night the new ones fell silent in every tunnel. There are many tunnels on the way to Lào Cai.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The new tool uses artificial intelligence, it does it on its own.&rdquo; It recognises more than the old ones, that is true. But somebody has to know what is normal in this company, somebody has to decide whether the laptop of the managing director may be cut off in the middle of a presentation, and somebody has to notice that three out of eight do not report at all. The tool in carriage 9 was in perfect condition. It was just that nobody was awake.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Sit down in a café and watch one single person for five minutes. Only write down what follows what. Comes in, looks around, goes to the counter, orders, sits down. Then think about which single line would have to be different for you to become curious. Goes to the counter and straight behind it. It is one word.</p>
<p>On your own computer, open the task manager or <code>top</code>. Choose three programs that you do not know and find out who started them. After a quarter of an hour you will have explained two of them. With the third you will notice how much more one would like to have a diary.</p>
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
