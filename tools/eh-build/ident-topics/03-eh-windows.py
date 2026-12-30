# Identity 1.3: Windows hardening. Checked against Microsoft Learn on the Security Compliance Toolkit (Policy Analyzer
# and LGPO), Microsoft security baselines and Intune security baselines, attack surface reduction rules (audit, warn
# and block modes, Defender events 1121 for block and 1122 for audit), App Control for Business (WDAC) and AppLocker,
# Microsoft's 2022 change to block VBA macros in Office files from the internet (Mark of the Web), BitLocker
# (manage-bde, Get-BitLockerVolume), Windows Defender Firewall cmdlets (Set-NetFirewallProfile), SMBv1 removal,
# PowerShell script block logging (event 4104) and removing PowerShell 2.0, the Windows security audit events 4624,
# 4625, 4688, 4698, 4720, 4732 and 1102 and the System event 7045, the MS17-010 bulletin (March 2017) and the WannaCry
# outbreak (May 2017) that used SMBv1, BlueKeep CVE-2019-0708 (RDP, May 2019), and the MITRE ATT&CK entries T1566.001,
# T1204.002, T1059.001, T1021.001, T1543.003, T1053.005 and T1685.005.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-windows')
K = Kit()

K.code('baseline_diff', r'''
# Compare a computer's settings with a security baseline, like Microsoft's Policy Analyzer does (made up values)
baseline = {"SMB1 protocol": "Disabled", "LLMNR": "Disabled", "PowerShell 2.0": "Removed",
            "Office macros from internet": "Blocked", "LSA protection": "Enabled", "Firewall inbound default": "Block",
            "Command line in event 4688": "Enabled"}
laptop = {"SMB1 protocol": "Enabled", "LLMNR": "Enabled", "PowerShell 2.0": "Removed",
          "Office macros from internet": "Blocked", "LSA protection": "Disabled", "Firewall inbound default": "Block",
          "Command line in event 4688": "Disabled"}
gaps = [k for k in baseline if laptop[k] != baseline[k]]
for k in baseline:
    mark = "GAP" if k in gaps else "ok "
    print(f"{mark} {k:28} laptop: {laptop[k]:9} baseline: {baseline[k]}")
print(f"{len(baseline) - len(gaps)} of {len(baseline)} match. Fix the gaps through Group Policy or Intune, not by hand.")
''')

K.code('events', r'''
# Turn a list of Windows security events into alerts (made up events)
MEANING = {4625: "failed sign in", 4720: "user account created", 4732: "member added to a local group",
           7045: "new service installed", 4698: "scheduled task created", 1102: "security log cleared"}
events = [("08:59", 4624, "asha"), ("09:01", 4625, "admin"), ("09:01", 4625, "admin"), ("09:02", 4625, "admin"),
          ("09:05", 4720, "helpdesk2"), ("09:06", 4732, "helpdesk2"), ("09:10", 7045, "UpdaterSvc"), ("09:12", 1102, "-")]
fails = sum(1 for _, eid, _ in events if eid == 4625)
for t, eid, who in events:
    if eid in MEANING and eid != 4625:
        level = "HIGH" if eid in (1102, 7045) else "check"
        print(f"{t} [{level}] {eid} {MEANING[eid]}: {who}")
print(f"{fails} failed sign ins for 'admin' in 2 minutes: worth a look, and a reason to rename or disable built in accounts")
''')

K.code('asr_rollout', r'''
# Rolling out attack surface reduction rules safely: audit first, then block where few real apps are affected (made up counts)
audit_hits = {"Block Office apps from creating child processes": {"WINWORD.EXE -> legacy_addin.exe": 3},
              "Block credential stealing from LSASS": {},
              "Block executable content from email and webmail": {},
              "Block Win32 API calls from Office macros": {"EXCEL.EXE finance_tool.xlsm": 41}}
for rule, hits in audit_hits.items():
    total = sum(hits.values())
    if total == 0:
        plan = "no real apps affected -> switch to Block"
    elif total < 10:
        plan = f"{total} hits from one known app -> add a narrow exclusion, then Block"
    else:
        plan = f"{total} hits -> keep Audit or Warn, ask the owners to fix the workflow"
    print(f"{rule}: {plan}")
''')

K.code('patch_tuesday', r'''
# Microsoft releases security updates on the second Tuesday of each month. Find it for any month.
import datetime

def second_tuesday(year, month):
    d = datetime.date(year, month, 1)
    while d.weekday() != 1:              # Monday is 0, Tuesday is 1
        d += datetime.timedelta(days=1)
    return d + datetime.timedelta(days=7)

for m in (1, 2, 3):
    pt = second_tuesday(2027, m)
    print(f"2027-{m:02d}: Patch Tuesday {pt}, test ring by {pt + datetime.timedelta(days=2)}, everyone by {pt + datetime.timedelta(days=14)}")
''')

K.code('exposure', r'''
# Which computers expose risky Windows services to the internet? (made up scan of your own address range)
RISKY = {3389: "RDP", 445: "SMB", 5985: "WinRM", 135: "RPC"}
seen = [("vpn-gw", 443, True), ("app-01", 3389, True), ("file-01", 445, False), ("hr-pc-12", 3389, False),
        ("old-srv", 445, True), ("web-02", 443, True)]
for host, port, internet in seen:
    if port in RISKY and internet:
        print(f"URGENT {host}: {RISKY[port]} ({port}) reachable from the internet -> close it, use VPN or a gateway")
    elif port in RISKY:
        print(f"ok     {host}: {RISKY[port]} only inside the network, still limit who can reach it")
''')

FIREWALL = '''# PowerShell as administrator: Windows Defender Firewall on, inbound blocked unless allowed
Set-NetFirewallProfile -Profile Domain,Private,Public -Enabled True -DefaultInboundAction Block -DefaultOutboundAction Allow
Get-NetFirewallProfile | Format-Table Name, Enabled, DefaultInboundAction
# Turn off the old SMBv1 protocol and PowerShell 2.0
Disable-WindowsOptionalFeature -Online -FeatureName SMB1Protocol -NoRestart
Disable-WindowsOptionalFeature -Online -FeatureName MicrosoftWindowsPowerShellV2Root -NoRestart
# Check disk encryption
Get-BitLockerVolume | Format-Table MountPoint, VolumeStatus, ProtectionStatus'''

ASR = '''# Put one ASR rule into audit mode first (the rule's GUID comes from Microsoft's ASR rules reference)
Add-MpPreference -AttackSurfaceReductionRules_Ids <rule-guid> -AttackSurfaceReductionRules_Actions AuditMode
# See which rules are set and how
Get-MpPreference | Select-Object AttackSurfaceReductionRules_Ids, AttackSurfaceReductionRules_Actions
# After a quiet audit period, switch the same rule to block
Add-MpPreference -AttackSurfaceReductionRules_Ids <rule-guid> -AttackSurfaceReductionRules_Actions Enabled'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why Windows computers need hardening', f'''
<h3>The flat in which a child is coming to visit</h3>
<p>Friends announce their visit, with a small child of two. You look around your flat, and suddenly it is a different one. The cleaning things under the sink. The corner of the table. The socket. The window that one can open with one finger. None of these things was ever a problem. You were the only one there, and you know what bleach is.</p>
<p>You do not have to throw anything away. You put a catch on the cupboard, move two things higher up, and close the window. After ten minutes the flat is still your flat.</p>
<p>A Windows computer in an office is such a flat. It can do a great deal, and some of it is still in it from the nineties, because somebody might need it. The visitor is an email attachment that somebody clicks on. It happens. The question is what is standing around in the open.</p>
{risk('An unhardened Windows computer can be taken over through a harmful attachment, an unpatched flaw, an old protocol such as SMBv1, an exposed remote desktop, or a user who has admin rights. One computer is then often used to reach the rest of the network.')}
{wwh('Windows hardening means applying a security baseline, removing old features, limiting what programs and users can do, encrypting disks and logging what happens.',
     'Windows is the most common office platform, and harmful attachments, stolen passwords and old protocols are still the most common ways in.',
     'Apply the Microsoft security baseline or CIS Benchmark, patch monthly, remove SMBv1, block macros from the internet, use ASR rules and app control, standard user accounts, BitLocker, the firewall and good audit logging.')}
<h3>Two months were enough</h3>
<p>In March 2017 Microsoft delivered an update for a hole in a very old way of sharing files, SMBv1. In May WannaCry used precisely this hole. The program jumped from computer to computer by itself. In Great Britain hospitals had to send patients home, since the computers were showing only a red window.</p>
<p>Whoever had installed the update between March and May had an ordinary Friday. Whoever had switched off SMBv1, because nobody had needed it for years, also. So there were two completely different ways of not being affected, and both of them would have cost an hour.</p>
{viz('ehwin')}
<h3>Follow the attachment</h3>
<p>In the animation an attachment comes onto a laptop on which nothing has been set up. Five layers, and it goes through all of them. &ldquo;Every layer here is free and built into Windows.&rdquo; Read this last sentence twice.</p>
<p>Then choose the defaults of a new Windows 11. Two layers are already on, Microsoft has learned something. And then the full equipment. Five layers. Now somebody can click, and it gets stuck. This is the aim. Not that nobody ever clicks. That will never happen.</p>
''', kw=['Windows hardening', 'endpoint hardening', 'WannaCry', 'MS17-010', 'SMBv1', 'NHS', 'BlueKeep', 'CVE-2019-0708', 'remote desktop', 'RDP'])

K.lesson('baseline', 'Baselines: Microsoft security baselines and CIS', f'''
<h3>The list from the manufacturer</h3>
<p>The company that builds the building blocks knows best which settings are sensible. Microsoft publishes a list of its recommendations for each version of Windows, free of charge, and in addition a small program that holds your computer against it.</p>
{run('baseline_diff')}
<h3>Three of seven</h3>
<p><code>GAP SMB1 protocol, laptop: Enabled</code>. There it is again, the thing from 2017. LLMNR, it comes in the next lesson but one. LSA protection, the fence from the last chapter. And the last one, that the log contains the complete command and not only the name of the program. Four gaps and three points where everything is right.</p>
<p>Below it says, &ldquo;Fix the gaps through Group Policy or Intune, not by hand.&rdquo; If you repair it by hand on this laptop, then it is right on this laptop. Until it is set up again. And the other 299 were never looked at.</p>
{table(['Tool', 'What it does', 'Where'], [
    ['Microsoft security baseline', 'Recommended settings for each Windows version', 'Security Compliance Toolkit download'],
    ['Policy Analyzer', 'Compares current settings with a baseline', 'Security Compliance Toolkit'],
    ['LGPO.exe', 'Applies policy to one computer, useful in labs', 'Security Compliance Toolkit'],
    ['Intune security baselines', 'The same idea for cloud managed devices', 'Microsoft Intune admin center'],
    ['CIS Benchmark for Windows', 'Independent baseline with Level 1 and Level 2', 'CIS website'],
    ['Group Policy', 'Pushes settings to computers in a domain', 'Active Directory']])}
<h3>First ten, then everybody</h3>
<p>Do not roll out such a list for everybody on a Monday morning. Somewhere in the company there is a machine for labels from 2008, and it speaks only the old language. Take ten people from different departments, let it run for two weeks, and ask them. Then you find the label machine before it finds you. For it there will be an exception, and it gets a network of its own.</p>
''', kw=['Microsoft security baseline', 'Security Compliance Toolkit', 'Policy Analyzer', 'LGPO', 'Intune', 'Group Policy', 'CIS Benchmark Windows', 'baseline'])

K.lesson('patch', 'Patching: Patch Tuesday and update rings', f'''
<h3>The second Tuesday</h3>
<p>There are things that come so regularly that one can put them in the calendar. The refuse collection, the rent. Microsoft delivers its security updates on the second Tuesday of each month.</p>
{run('patch_tuesday')}
<h3>Three dates per month</h3>
<p>For January 2027 the program says: published on the 12th, the test group by the 14th, everybody by the 26th. So two weeks. Why not immediately for everybody? Because now and then an update breaks something. If this happens to ten people, then it is a bad morning. If it happens to 3,000, it is in the newspaper.</p>
<p>And why not later? Because on the same Tuesday others are also reading. They compare the new version with the old one and see what was repaired. So they know where the hole was. From this day on a clock is ticking for everybody who has not yet installed it.</p>
{steps('A monthly patch cycle', ['Patch Tuesday: read Microsoft’s release notes and check which flaws are already exploited.',
       'Day 1 to 2: install on the test ring and check key business apps.',
       'Day 3 to 7: pilot ring, a few people from each team.',
       'By day 14: everyone, with a deadline that forces a restart.',
       'Report computers that missed the deadline and fix them one by one.'])}
<h3>The one that is never there</h3>
<p>At the end of the month 294 out of 300 have been done. The six others are the actual work. A laptop is lying in the cupboard of somebody on parental leave. One is with the sales person who always clicks &ldquo;Remind me later&rdquo;. One belongs to the boss.</p>
<p>It is tempting to say, &ldquo;98 percent, great.&rdquo; But whoever wants to get in does not need 98 percent. They need one. So the last step in the list is called one by one, with a name.</p>
<p>And if an update is described as &ldquo;is already being exploited&rdquo;, then the two weeks do not apply. Then it is two days.</p>
''', kw=['patching', 'Patch Tuesday', 'second Tuesday', 'update rings', 'Windows Update for Business', 'WSUS', 'Intune', 'out of support', 'end of life'])

K.lesson('legacy', 'Switching off old features', f'''
<h3>The box of old keys</h3>
<p>In many families there is a tin in the hallway with keys. Nobody knows which doors they belong to. Nobody throws them away, because it could be that one still needs one of them. Windows has such a tin.</p>
{table(['Old feature', 'Why it is a risk', 'How to turn it off'], [
    ['SMBv1', 'Old, unsafe, used by WannaCry', '<code>Disable-WindowsOptionalFeature -Online -FeatureName SMB1Protocol</code>'],
    ['PowerShell 2.0', 'Skips modern logging and protections', '<code>Disable-WindowsOptionalFeature -Online -FeatureName MicrosoftWindowsPowerShellV2Root</code>'],
    ['LLMNR', 'Name requests any local machine can answer', 'Group Policy: Turn off multicast name resolution'],
    ['NetBIOS over TCP/IP', 'Same problem as LLMNR', 'Network adapter settings or DHCP option'],
    ['Unsigned SMB', 'File traffic could be changed in transit', 'Group Policy: require SMB signing'],
    ['Office macros from the internet', 'Main way harmful documents run code', 'Blocked by default since 2022, keep it that way with policy']])}
<h3>Whoever calls into the corridor</h3>
<p>The third line, LLMNR, is worth a small story. In an office somebody is looking for the printer. They cannot find it on the plan. So they open the door and call down the corridor, &ldquo;Where is the printer?&rdquo; In a friendly company somebody answers. And if somebody is standing in the corridor who does not belong there, then they can answer as well. &ldquo;Here! Come over here, and please show me your badge first.&rdquo;</p>
<p>Computers do precisely this if they do not find a name in the address book. They call into the network, and believe the first answer. The function comes from a time in which small offices had no address book. Today everybody has one. So one switches the calling off, and nobody notices anything.</p>
<h3>Who still needs it</h3>
<p>Before you throw something away, you look at whether it is still being used. For each of these old functions one can have a log written for a few weeks. If in four weeks nobody has spoken SMBv1, then it can go. If the label machine has done it, you know which one it is.</p>
<p>The last line in the table is worth more than all the others together. Since 2022 documents from the internet have no longer been allowed to run small programs without further ado. For twenty years this was the most popular way into companies. Make sure that nobody has switched it back on &ldquo;because of that one Excel table&rdquo;.</p>
''', kw=['legacy protocols', 'SMBv1', 'PowerShell 2.0', 'LLMNR', 'NetBIOS', 'SMB signing', 'Windows 11 24H2', 'macros', 'Mark of the Web'])

K.lesson('asr', 'Attack surface reduction rules and app control', f'''
<h3>The catch on the cupboard</h3>
<p>A catch on the cupboard with the cleaning things does not prevent anybody from cleaning. Adults press it, and it opens. It only prevents a particular movement which a small child makes and an adult does not.</p>
<p>In Windows there are about twenty such catches, called ASR rules. Each one prevents a movement that hardly any real work needs. Word starts another program. A file from an email runs at once. Something wants to look at the place with the passwords. Who needs Word to start other programs? Hardly anyone. Almost every harmful document does.</p>
{run('asr_rollout')}
<h3>First watch</h3>
<p>Before one lets the catches snap into place, one leaves them open for a few weeks and only counts how often they would have caught. The output has four lines and three different answers.</p>
<p>Twice &ldquo;no real apps affected&rdquo;. Switch it on, today. Once three hits from a single known program. This gets a small exception, and then switch it on. And once 41 hits. If you let this one snap shut, then on Monday 41 people cannot work, and on Tuesday the whole thing will be switched off again. Leave it on watch, and talk to the department. Perhaps there is an old table with a small program in it that nobody dares to touch. That is a project of its own.</p>
{show('ASR rules with PowerShell', ASR, {2: 'Audit mode only records. Nothing is blocked yet.', 4: 'Shows the rule IDs and the action for each.', 6: 'Enabled means block.'}, 'powershell')}
{versus('Ways to limit what runs', ['', 'ASR rules', 'AppLocker', 'App Control for Business (WDAC)'], [
    ['What it controls', 'Specific risky behaviours', 'Which programs and scripts users may run', 'Which code may run on the whole system'],
    ['Effort', 'Low', 'Medium', 'Higher'],
    ['Strength', 'Good', 'Good', 'Strongest'],
    ['Start with', 'Audit mode', 'Audit mode', 'Audit mode with a base policy']],
    'Start with ASR rules, then move high value computers to app control.')}
<h3>The guest list instead of the catch</h3>
<p>The strictest form is a list of everything that may run. What is not on it does not start. For a till in a supermarket this is ideal, it runs three programs, every day the same ones. For a developer who installs something new every day it is torture. So begin where life is monotonous and the damage would be great. Tills, machines in the production hall, the computers of the administrators.</p>
''', kw=['attack surface reduction', 'ASR rules', 'audit mode', 'warn mode', 'block mode', 'Defender event 1121', 'Defender event 1122', 'App Control for Business', 'WDAC', 'AppLocker', 'allow listing'])

K.lesson('users', 'Standard users, UAC, encryption and the firewall', f'''
<h3>The child gets a spoon</h3>
<p>At the table the adults have knives, and the child gets a spoon. Not as a punishment. It is sufficient for the soup.</p>
<p>Most people at work need nothing for which one would have to be an administrator. They write, calculate, make telephone calls. If they are one all the same, &ldquo;because it was always like that&rdquo;, then each attachment on which they click is an administrator as well.</p>
{show('Firewall, old features and BitLocker with PowerShell', FIREWALL, {2: 'All three profiles on, incoming traffic blocked unless allowed.', 5: 'Removes SMBv1.', 6: 'Removes PowerShell 2.0.', 8: 'ProtectionStatus On means the disk is encrypted and protected.'}, 'powershell')}
{run('exposure')}
<h3>Two that have to be closed immediately</h3>
<p><code>app-01</code>: remote control reachable from the internet. <code>old-srv</code>: file sharing reachable from the internet. Both URGENT. The two others have the same functions, but only inside the house.</p>
<p>Remote control on the open internet is one of the most frequent beginnings of the stories that end with a blackmail letter. There are programs that try passwords there day and night, and one day one of them fits. Whoever needs to get in from outside goes through a gateway with a second factor, and only from there to the computer.</p>
<h3>The laptop on the train</h3>
<p>Somebody leaves their laptop on the train. How bad is it? Without encryption somebody takes the disk out, connects it to their own computer and reads everything. No password for this is necessary. With BitLocker the disk is a piece of metal.</p>
<p>It costs nothing and is switched on with new devices in many cases. Only one thing is important, the recovery key has to be kept somewhere other than on the laptop. Otherwise one day a small repair makes it into a piece of metal for you as well.</p>
''', kw=['standard user', 'least privilege', 'UAC', 'separate admin account', 'BitLocker', 'TPM 2.0', 'Secure Boot', 'recovery key', 'Windows Defender Firewall', 'Set-NetFirewallProfile', 'RDP gateway', 'VPN'])

K.lesson('logging', 'Logging and detection on Windows', f'''
<h3>The camera without a film</h3>
<p>In a shop there is a camera hanging above the till. After the break-in it turns out that it had never been switched on. The things that Windows writes down by default are something like this. A great deal is there, and precisely the parts that one would need are missing.</p>
{run('events')}
<h3>Seven minutes</h3>
<p>Read the four lines as a story. 9:05, a new account, <code>helpdesk2</code>. 9:06, it is put into a group, presumably that of the administrators. 9:10, a new service with the friendly name <code>UpdaterSvc</code>. 9:12, the log is cleared.</p>
<p>Each on its own has a harmless explanation. Somebody new has started at the help desk. A program has been installed. But nobody in the world clears the log as part of their ordinary work. This line makes all the others bad in retrospect. And how do you know about it at all if it was cleared? Because a copy had already gone to a different machine in the same second. On the computer itself the page is empty.</p>
<p>And at the bottom three failed attempts for <code>admin</code>. A name that everybody guesses. So it is better if it does not exist at all.</p>
{detect('Windows signals', [
    ['Many failed sign ins (4625) for one account', 'Security log, SIEM', 'Check the source, lock or reset if needed'],
    ['New user created (4720) and added to a group (4732)', 'Security log', 'Match against a ticket, remove if unplanned'],
    ['New service installed (7045)', 'System log', 'Check the program path and who installed it'],
    ['New scheduled task (4698)', 'Security log', 'Check the command it runs'],
    ['Security log cleared (1102)', 'Security log, SIEM keeps a copy', 'Treat as high priority'],
    ['PowerShell script blocks with unusual content (4104)', 'PowerShell Operational log', 'Review the script and the user'],
    ['ASR rule blocks (1121)', 'Defender Operational log, Defender portal', 'Find which file or email triggered it']])}
<h3>Three numbers to remember</h3>
<p>Nobody learns all of these numbers by heart. But three are worth it, as you will meet them everywhere. 4625, a failed login. 4688, a program was started. 1102, somebody cleared the log. With these three you can already have a conversation with any analyst.</p>
{attck([
    ['Phishing: spearphishing attachment (T1566.001)', 'Prevent: Mark of the Web macro block, ASR rules. Detect: ASR events, email filtering.'],
    ['User execution: malicious file (T1204.002)', 'Prevent: app control, standard users.'],
    ['Command and scripting interpreter: PowerShell (T1059.001)', 'Prevent: remove PowerShell 2.0, constrained language. Detect: event 4104.'],
    ['Remote services: remote desktop (T1021.001)', 'Prevent: no RDP from the internet, NLA, gateway with MFA. Detect: 4624 logon type 10.'],
    ['Create or modify system process: Windows service (T1543.003)', 'Detect: event 7045.'],
    ['Scheduled task (T1053.005)', 'Detect: event 4698.'],
    ['Disable or modify tools: clear Windows event logs (T1685.005)', 'Detect: event 1102, central log copies.']])}
''', kw=['Windows logging', 'advanced audit policy', 'auditpol', 'event 4688', 'command line logging', 'script block logging', 'event 4104', 'event 4625', 'event 4720', 'event 4732', 'event 7045', 'event 4698', 'event 1102', 'SIEM', 'T1566.001', 'T1204.002', 'T1059.001', 'T1021.001', 'T1543.003', 'T1053.005', 'T1685.005'])

K.lesson('setup', 'Setting it up: a hardened practice Windows machine', f'''
<h3>The practice flat</h3>
<p>Microsoft gives away a complete Windows for companies for 90 days for testing. In a virtual machine you can do everything with it that you should not do with your own computer.</p>
{setup('Harden a Windows 11 evaluation virtual machine', [
    ['Create the lab', 'Download the free Windows 11 Enterprise evaluation from the Microsoft Evaluation Center, install it in VirtualBox or Hyper-V, and take a snapshot.'],
    ['Get the toolkit', 'Download the Microsoft Security Compliance Toolkit: the Windows 11 baseline, Policy Analyzer and LGPO.'],
    ['Compare first', 'Open Policy Analyzer, add the baseline, and compare it with the effective state of your machine. Save the report.'],
    ['Apply the baseline', 'Run the baseline’s local install script, which uses LGPO, as administrator. Restart.'],
    ['Old features and firewall', 'Run the PowerShell commands from this chapter, then <code>Get-WindowsOptionalFeature -Online -FeatureName SMB1Protocol</code> to confirm.'],
    ['ASR in audit', 'Turn on two or three ASR rules in audit mode, then look for events 1122 in Event Viewer under Applications and Services Logs, Microsoft, Windows, Windows Defender, Operational.'],
    ['Logging', 'Check <code>auditpol /get /category:*</code>, turn on script block logging with Group Policy, then run any small script and find event 4104.'],
    ['Compare again', 'Run Policy Analyzer again and see the gaps close.']])}
{lab('Only on your own evaluation virtual machine: download the harmless EICAR test file from eicar.org and watch Microsoft Defender catch it. Then open Event Viewer and find the matching Defender event. EICAR contains no harmful code at all, it exists only so defenders can test their tools.')}
<h3>What surprises most people</h3>
<p>Two things. How many gaps there are before, even though it is a brand-new Windows. And how little one notices afterwards. You open the browser, write a text, print something. Everything as always. This is the best thing that one can say about a catch on a cupboard.</p>
<p>If something no longer works after all, then this is an even better exercise. Which of the settings is it? Look it up in the event log and not on the internet. It is almost always written there, with a number and the name of the rule.</p>
''', kw=['setup', 'Windows 11 evaluation', 'Evaluation Center', 'Hyper-V', 'VirtualBox', 'Security Compliance Toolkit', 'Policy Analyzer', 'LGPO', 'auditpol', 'Event Viewer', 'EICAR'])

K.lesson('teams', 'Red, Blue and Purple on Windows computers', f'''
<h3>The test page with the catches</h3>
{teams('With written permission, checks laptops and servers against the baseline, looks for missing patches, old protocols, local admin rights and exposed remote desktop, and reports what one compromised laptop could reach.',
       'Applies the baseline through Group Policy or Intune, runs monthly patch rings, removes SMBv1 and PowerShell 2.0, rolls out ASR rules and app control, keeps users standard, encrypts with BitLocker and sends logs to the SIEM.',
       'Uses harmless test files such as EICAR and Microsoft’s own ASR test pages to confirm each layer blocks and alerts, and tracks which ASR rules move from audit to block each quarter.')}
<p>Microsoft has a page with harmless files, one for each catch. One opens it on a normal office computer, clicks through, and notes for each whether it was blocked and whether a message arrived with the security team.</p>
<p>Do it on three different computers. One from the head office, one from the branch, one that belongs to somebody in the field. With the first everything is right, since that is where the people sit who set it up. In the branch two catches are missing, &ldquo;the policy has never arrived there&rdquo;. And with the one from the field it turns out that it has not been in touch with the company for five months.</p>
<p>These differences are the result. On paper there is one Windows in the company. In reality there are eleven.</p>
''', kw=['red team', 'blue team', 'purple team', 'ASR test', 'EICAR'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Updates on, standard user, Defender and firewall on, BitLocker on.</p>',
    '<p>Microsoft or CIS baseline, Policy Analyzer, SMBv1 and PowerShell 2.0 removed, macros from the internet blocked.</p>',
    '<p>Patch rings, ASR rules moved from audit to block, LAPS, Credential Guard, script block logging into a SIEM.</p>',
    '<p>App Control for Business across the fleet, privileged access workstations, measured boot and device health checks.</p>')}
{grow('Explain why patches and standard accounts matter.', 'Harden and check a Windows machine yourself.', 'Run Windows hardening across a whole company.')}
<h3>Five layers with holes</h3>
<p>Suppose each of the five layers stops only 80 percent of attachments. Not one of them is good. How many get through all five? One fifth of one fifth of one fifth of one fifth of one fifth.</p>
{f"One layer lets through {20} percent, five layers {0.2**5*100:.3f} percent, which is one in {round(1/0.2**5):,}"}
<p>With 3,000 harmful attachments a year that get past the mail filter, it would be 600 with one layer and about one with five. In reality the layers are not completely independent of each other, and so it is a little more. But nobody has to be perfect. The five of them only have to have their holes in different places.</p>
<p>And this also shows what happens if somebody says, &ldquo;We have an expensive antivirus, we do not need the rest.&rdquo; Then it is one layer. Even if it stops 95 percent, that is 150 a year.</p>
<h3>A second example: the kindergarten in Montevideo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a quiet street in Montevideo there is a kindergarten with 34 children. The director, Lucía Etcheverry, took it over from her aunt. The house is from 1930, with high doors and a beautiful, dangerous staircase.</p>
<p>&ldquo;My aunt never had an accident,&rdquo; said Lucía&rsquo;s mother. &ldquo;She was lucky,&rdquo; said Lucía.</p>
<p>She began with a list from the ministry, 60 points. She could have thought of half of them herself. The other half not. That in a room for two-year-olds there must be no curtain cords, for instance. In the store she found a box with old toys, from the aunt&rsquo;s time. Painted wooden blocks. &ldquo;The paint is from 1960,&rdquo; said a father who works in a laboratory. The blocks are now standing in a display case in the office. They are really very pretty.</p>
<p>Then came the catches for the cupboards. She had bought them and wanted to screw them all on in one weekend. The cook, Doña Mirta, 63, said, &ldquo;For two weeks you put a piece of tape on, and each evening you look at where it is torn.&rdquo; This was wise. At eleven cupboards it was never torn. These got a catch. At one it was torn 40 times a day, it was the one with the plates. They cleared this one out and put things in it with which nobody can hurt themselves. &ldquo;A catch there,&rdquo; said Mirta, &ldquo;and by Thursday I would have broken it off.&rdquo;</p>
<p>Each teacher has a key for her own room and for the garden. The key for the kitchen hangs with Mirta and the one for the staircase with Lucía. New trainees sometimes ask whether they are not trusted. Lucía then shows them her own ring. There is no key for the kitchen on it either.</p>
<p>By the door there is a book. Who brought which child, who fetched it. One afternoon at four a page was missing. Not an entry, the entire page. Everybody was there, nothing had happened, and still Lucía did not leave until she knew. A three-year-old had needed paper for an aeroplane. It took an hour until they found it, on the roof of the shed. Since then each evening somebody has taken a photo of the page.</p>
<p>And on the second Tuesday of the month there is a meeting at which nothing is discussed except what has broken. A loose board. A hinge. First they repair it in the room of the oldest children and look for two days whether it holds. The oldest are the most careful testers, says Lucía. &ldquo;If something can be broken, then they will find out how.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Windows is unsafe, that is just how it is.&rdquo; Almost everything in this chapter is already built in and switched off, or half switched on. Somebody has to decide that it is to be on. The old laptop in the animation and the one with five green layers are the same Windows, on the same device, for the same price.</p>
''', kw=['beginner', 'expert', 'privileged access workstation'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through your kitchen on your knees, literally, at the height of a two-year-old. What do you see that you never see otherwise? After two minutes you have a list of three things that could be moved higher.</p>
<p>Then do this at your computer. Under Settings, Accounts, it says whether you are an administrator. If you are the only one who uses it, then you almost certainly are. Create a second account for administration and make your everyday one an ordinary one. For the first two days you will be asked for the password now and then. After that hardly ever, and you will be surprised at how rarely you really needed the knives.</p>
{recap([
    '<b>Why</b>: WannaCry 2017 used SMBv1 two months after MS17-010 was released. BlueKeep 2019 hit exposed remote desktop.',
    '<b>Baseline</b>: Microsoft security baseline or CIS, applied with Group Policy or Intune, checked with Policy Analyzer.',
    '<b>Patching</b>: Patch Tuesday, rings, everyone within about two weeks, faster for exploited flaws.',
    '<b>Old features</b>: remove SMBv1 and PowerShell 2.0, turn off LLMNR and NetBIOS, require SMB signing, keep internet macros blocked.',
    '<b>Limit</b>: ASR rules from audit to block, AppLocker or App Control for Business, standard users, LAPS.',
    '<b>Protect</b>: BitLocker with saved recovery keys, TPM and Secure Boot, firewall inbound block, no RDP on the internet.',
    '<b>Watch</b>: 4688 with command lines, 4104, 4625, 4720, 4732, 4698, 7045, 1102, Defender 1121 and 1122, all sent to a SIEM.'],
    'Identity 2.1: Active Directory defence.')}
{files('Two tasks: a baseline gap finder and a Patch Tuesday calculator.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What should everyday work on Windows use?', ['An admin account', 'A standard user account', 'The built in Administrator', 'A shared account'], 1, 'Least privilege.', 'Harmful files then get only limited rights.')
K.quiz('e', 'When does Microsoft release its regular security updates?', ['Every Friday', 'The second Tuesday of each month', 'Once a year', 'Never on a schedule'], 1, 'Patch Tuesday.', 'Urgent fixes can come in between.')
K.quiz('e', 'What does BitLocker protect against?', ['Phishing', 'Files being read from a lost or stolen disk', 'Slow internet', 'Spam'], 1, 'Disk encryption.', 'Save the recovery keys centrally.')
K.quiz('e', 'Should remote desktop be reachable directly from the internet?', ['Yes', 'No, use a VPN or gateway with multi factor sign in', 'Only on weekends', 'Only for admins'], 1, 'Never directly.', 'BlueKeep showed how risky it is.')
K.quiz('m', 'Which old protocol did WannaCry use to spread in 2017?', ['HTTP', 'SMBv1', 'DNS', 'SSH'], 1, 'File sharing.', 'MS17-010 had fixed it two months earlier.')
K.quiz('m', 'What does an ASR rule in audit mode do?', ['Blocks everything', 'Records what it would have blocked without blocking', 'Deletes files', 'Nothing at all'], 1, 'Record only.', 'Audit first, then block.')
K.quiz('m', 'Which Microsoft tool compares your settings with a security baseline?', ['Paint', 'Policy Analyzer', 'Task Manager', 'Notepad'], 1, 'Security Compliance Toolkit.', 'LGPO applies settings, Policy Analyzer compares them.')
K.quiz('m', 'Why turn off LLMNR?', ['It is slow', 'Any machine on the local network could answer its name requests falsely', 'It uses too much disk', 'It is needed for DNS'], 1, 'Local name requests.', 'DNS should answer names.')
K.quiz('m', 'Which event ID records PowerShell script blocks?', ['4104', '4624', '7045', '1102'], 0, 'PowerShell Operational.', 'Turn on script block logging.')
K.quiz('h', 'Which event shows the security log was cleared?', ['4625', '1102', '4720', '4732'], 1, 'Indicator removal.', 'A SIEM copy keeps the evidence.')
K.quiz('h', 'What does App Control for Business (WDAC) do?', ['Speeds up apps', 'Lets only approved code run', 'Encrypts the disk', 'Updates apps'], 1, 'Allow listing.', 'The strongest way to limit what runs.')
K.quiz('h', 'Why remove PowerShell 2.0?', ['It is a game', 'It lacks modern logging and protections, so it can be used to avoid them', 'It costs money', 'It needs a TPM'], 1, 'Older engine.', 'Modern PowerShell logs script blocks.')
K.quiz('x', 'Which Defender event ID records an ASR rule block?', ['1121', '1122', '4688', '5007'], 0, 'One digit apart from audit.', '1122 is audit, 5007 is a settings change.')
K.quiz('x', 'Why did Microsoft release BlueKeep fixes even for Windows XP in 2019?', ['XP was still supported', 'The flaw was so serious and could spread without any user action', 'By mistake', 'For a contest'], 1, 'Wormable.', 'Out of support systems still received an emergency fix.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'MS17-010 was released on 14 March 2017 and WannaCry spread on 12 May 2017. How many days apart?', '59', 'March 14 to May 12.', ['Rest of March: 17 days.', 'April: 30 days. May: 12 days.', eq('17 + 30 + 12 = 59 days')], check=(__import__('datetime').date(2017, 5, 12) - __import__('datetime').date(2017, 3, 14)).days)
K.calc('e', 'A company has 400 laptops and 60 still have SMBv1 on. What percent is that?', '15', '60 / 400.', ['Count: 60.', '/ 400 = 0.15.', eq('15%')], check=15)
K.calc('e', 'Policy Analyzer shows 7 settings checked and 3 gaps. How many match?', '4', '7 &minus; 3.', ['Checked: 7.', 'Gaps: 3.', eq('4 match')], check=4)
K.calc('m', 'Patch rings: 5% test, 20% pilot, the rest broad. With 2,000 computers, how many are in the broad ring?', '1500', '2,000 &times; 75%.', ['Test and pilot: 25%.', 'Broad: 75%.', eq('2,000 &times; 0.75 = 1,500')], check=1500)
K.calc('m', 'An ASR rule logged 41 audit hits from one app in 4 weeks. On average how many per week?', '10.25', '41 / 4.', ['Total: 41.', 'Weeks: 4.', eq('10.25 per week')], check=10.25)
K.calc('m', 'In January 2027, the first day of the month is a Friday. What date is Patch Tuesday?', '12', 'First Tuesday, then add 7.', ['Friday 1, so Tuesday is the 5th.', 'Second Tuesday: 5 + 7.', eq('12 January 2027')], check=12)
K.calc('h', 'A laptop is lost. 30% of 500 laptops lack BitLocker. If 10 laptops are lost each year at random, how many lost laptops are expected to be unencrypted?', '3', '10 &times; 30%.', ['Chance one is unencrypted: 0.3.', 'Lost: 10.', eq('10 &times; 0.3 = 3')], check=3)
K.calc('h', 'Each layer in a five layer defence misses a harmful file 10% of the time, independently. What percent of files pass all five? Give the answer as a number like 0.001.', '0.001', '0.1^5 &times; 100.', ['Chance to pass all: 0.1^5 = 0.00001.', 'As a percent: &times; 100.', eq('0.001%')], check=0.001)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('gaps', 'e', 'A baseline gap finder',
         '<p>Write <code>gaps(baseline, current)</code>. Both are dictionaries from setting name to value. Return a sorted list of setting names where current differs from baseline, including settings missing from current.</p>',
         '''
def gaps(baseline, current):
    # your code here
    pass
''', [('gaps({"SMB1": "Off", "LLMNR": "Off"}, {"SMB1": "On", "LLMNR": "Off"})', ['SMB1']),
      ('gaps({"A": 1}, {"A": 1})', []),
      ('gaps({"B": 1, "A": 2}, {})', ['A', 'B'])],
         '''
def gaps(baseline, current):
    return sorted(k for k, v in baseline.items() if current.get(k) != v)
''', 'Use dict.get, which returns None for a missing key.', '<p>Policy Analyzer and compliance tools do exactly this on thousands of settings.</p>')
K.assign('ptuesday', 'm', 'A Patch Tuesday calculator',
         '<p>Write <code>patch_day(year, month)</code> that returns the day of the month (an int) of the second Tuesday.</p>',
         '''
import datetime

def patch_day(year, month):
    # your code here
    pass
''', [('patch_day(2027, 1)', 12), ('patch_day(2026, 12)', 8), ('patch_day(2027, 6)', 8)],
         '''
import datetime

def patch_day(year, month):
    d = datetime.date(year, month, 1)
    first = 1 + (1 - d.weekday()) % 7
    return first + 7
''', 'weekday() gives Monday 0 and Tuesday 1. Find the first Tuesday, then add 7.', '<p>Teams plan test rings around this date every month.</p>')

K.must('Why', 'WannaCry 2017 spread through SMBv1 two months after MS17-010. BlueKeep CVE-2019-0708 hit exposed RDP. Patch and remove old features.')
K.must('Baseline and patching', 'Microsoft security baseline or CIS via Group Policy or Intune, Policy Analyzer, Patch Tuesday (second Tuesday), rings, about two weeks to everyone.')
K.must('Old features', 'Remove SMBv1 and PowerShell 2.0, turn off LLMNR and NetBIOS, require SMB signing, keep macros from the internet blocked.')
K.must('Limit and protect', 'ASR rules audit then block, AppLocker or App Control for Business, standard users, LAPS, BitLocker, TPM and Secure Boot, firewall inbound block, no RDP on the internet.')
K.must('Watch', '4688 with command line, 4104, 4625, 4720, 4732, 4698, 7045, 1102, Defender 1121 and 1122, central SIEM.')

T = K.topic(
    slug='eh-windows', topic='eh-windows', step=(1, 'Credentials and hardening', 'eh-i1', 'Storing passwords and secrets safely, and hardening Linux and Windows computers.', 'Identity and endpoint defence'),
    title='Windows hardening: security baselines, patching, ASR rules, app control, BitLocker and event logging', short='Windows hardening', badge='1.3', minutes=85,
    lead='How defenders harden Windows laptops and servers: Microsoft and CIS baselines, Patch Tuesday rings, removing SMBv1 and other old features, attack surface reduction rules, app control, standard users, BitLocker, the firewall and the event IDs that matter.',
    desc='Windows hardening, Microsoft security baseline, Security Compliance Toolkit, Policy Analyzer, LGPO, Intune, Group Policy, Patch Tuesday, SMBv1, WannaCry, MS17-010, BlueKeep, LLMNR, PowerShell 2.0, ASR rules, App Control for Business, WDAC, AppLocker, BitLocker, Windows Defender Firewall, event 4688, event 4104, event 1102, EICAR',
    summary='Why Windows needs hardening, baselines, patch rings, old features, ASR rules and app control, standard users and encryption, logging, setup steps and team roles.',
    keywords=['Windows hardening', 'security baseline', 'ASR rules', 'App Control for Business', 'BitLocker', 'Windows event logs'],
    recap='<p>Apply a baseline centrally, patch in monthly rings, remove old features, move ASR rules from audit to block, keep users standard, encrypt disks and send key events to a SIEM.</p>',
    added='2026-12-02')
