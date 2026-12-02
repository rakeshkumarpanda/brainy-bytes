# Identity 1.3: Windows hardening. Checked against Microsoft Learn on the Security Compliance Toolkit (Policy Analyzer
# and LGPO), Microsoft security baselines and Intune security baselines, attack surface reduction rules (audit, warn
# and block modes, Defender events 1121 for block and 1122 for audit), App Control for Business (WDAC) and AppLocker,
# Microsoft's 2022 change to block VBA macros in Office files from the internet (Mark of the Web), BitLocker
# (manage-bde, Get-BitLockerVolume), Windows Defender Firewall cmdlets (Set-NetFirewallProfile), SMBv1 removal,
# PowerShell script block logging (event 4104) and removing PowerShell 2.0, the Windows security audit events 4624,
# 4625, 4688, 4698, 4720, 4732 and 1102 and the System event 7045, the MS17-010 bulletin (March 2017) and the WannaCry
# outbreak (May 2017) that used SMBv1, BlueKeep CVE-2019-0708 (RDP, May 2019), and the MITRE ATT&CK entries T1566.001,
# T1204.002, T1059.001, T1021.001, T1543.003, T1053.005 and T1070.001.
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
{talk('Most offices run on Windows laptops and Windows servers, so they are the first thing many intruders meet, usually through an email attachment, a stolen password or an exposed remote desktop. Two stories show why hardening and patching matter. In March 2017 Microsoft released update MS17-010 for a flaw in the old SMBv1 file sharing protocol. Two months later, in May 2017, the WannaCry ransomware used that same flaw to spread from computer to computer across the world, hitting hospitals in the UK’s National Health Service among many others. Computers that had installed the update, or had SMBv1 turned off, were not affected. In May 2019 Microsoft warned about BlueKeep (CVE-2019-0708), a remote desktop flaw so serious it even released fixes for Windows XP, which was long out of support. The lesson is simple: patch fast, switch off old features, and never put remote desktop straight on the internet.')}
{risk('An unhardened Windows computer can be taken over through a harmful attachment, an unpatched flaw, an old protocol such as SMBv1, an exposed remote desktop, or a user who has admin rights. One computer is then often used to reach the rest of the network.')}
{wwh('Windows hardening means applying a security baseline, removing old features, limiting what programs and users can do, encrypting disks and logging what happens.',
     'Windows is the most common office platform, and harmful attachments, stolen passwords and old protocols are still the most common ways in.',
     'Apply the Microsoft security baseline or CIS Benchmark, patch monthly, remove SMBv1, block macros from the internet, use ASR rules and app control, standard user accounts, BitLocker, the firewall and good audit logging.')}
{viz('ehwin')}
''', kw=['Windows hardening', 'endpoint hardening', 'WannaCry', 'MS17-010', 'SMBv1', 'NHS', 'BlueKeep', 'CVE-2019-0708', 'remote desktop', 'RDP'])

K.lesson('baseline', 'Baselines: Microsoft security baselines and CIS', f'''
{talk('As with Linux, start from a baseline someone has already tested. Microsoft publishes free security baselines for each Windows version in its Security Compliance Toolkit, together with Policy Analyzer, which compares your settings with the baseline, and LGPO, which applies settings on a single computer. Intune offers the same baselines for cloud managed devices. CIS Benchmarks for Windows are another popular choice. Apply the baseline through Group Policy or Intune, never by hand on each computer, so every machine stays the same and changes are recorded. Test it on a small group first, because a few settings may affect old business software.')}
{run('baseline_diff')}
{table(['Tool', 'What it does', 'Where'], [
    ['Microsoft security baseline', 'Recommended settings for each Windows version', 'Security Compliance Toolkit download'],
    ['Policy Analyzer', 'Compares current settings with a baseline', 'Security Compliance Toolkit'],
    ['LGPO.exe', 'Applies policy to one computer, useful in labs', 'Security Compliance Toolkit'],
    ['Intune security baselines', 'The same idea for cloud managed devices', 'Microsoft Intune admin center'],
    ['CIS Benchmark for Windows', 'Independent baseline with Level 1 and Level 2', 'CIS website'],
    ['Group Policy', 'Pushes settings to computers in a domain', 'Active Directory']])}
''', kw=['Microsoft security baseline', 'Security Compliance Toolkit', 'Policy Analyzer', 'LGPO', 'Intune', 'Group Policy', 'CIS Benchmark Windows', 'baseline'])

K.lesson('patch', 'Patching: Patch Tuesday and update rings', f'''
{talk('Microsoft releases security updates on the second Tuesday of every month, known as Patch Tuesday, and sometimes sends urgent fixes in between. Install them in rings: first a small test group of computers, then a wider pilot, then everyone, usually within two weeks, and faster when a flaw is already being used in attacks. Windows Update for Business, Intune or WSUS can manage the rings. Do not forget third party software such as browsers, PDF readers and Java, and plan to replace computers running Windows versions that no longer receive updates.')}
{run('patch_tuesday')}
{steps('A monthly patch cycle', ['Patch Tuesday: read Microsoft’s release notes and check which flaws are already exploited.',
       'Day 1 to 2: install on the test ring and check key business apps.',
       'Day 3 to 7: pilot ring, a few people from each team.',
       'By day 14: everyone, with a deadline that forces a restart.',
       'Report computers that missed the deadline and fix them one by one.'])}
''', kw=['patching', 'Patch Tuesday', 'second Tuesday', 'update rings', 'Windows Update for Business', 'WSUS', 'Intune', 'out of support', 'end of life'])

K.lesson('legacy', 'Switching off old features', f'''
{talk('Windows keeps many old features so that old software still works, and some of them are favourite tools for intruders. SMBv1 is the old file sharing protocol WannaCry used, and current Windows versions no longer install it by default, but older or upgraded computers may still have it. PowerShell 2.0 lacks the logging and protections of newer versions, so remove it. LLMNR and NetBIOS name resolution let computers ask the whole local network for a name when DNS fails, which anyone on the network can answer falsely, so turn them off with Group Policy. Require SMB signing, which Windows 11 version 24H2 does by default, so file sharing traffic cannot be changed in transit.')}
{table(['Old feature', 'Why it is a risk', 'How to turn it off'], [
    ['SMBv1', 'Old, unsafe, used by WannaCry', '<code>Disable-WindowsOptionalFeature -Online -FeatureName SMB1Protocol</code>'],
    ['PowerShell 2.0', 'Skips modern logging and protections', '<code>Disable-WindowsOptionalFeature -Online -FeatureName MicrosoftWindowsPowerShellV2Root</code>'],
    ['LLMNR', 'Name requests any local machine can answer', 'Group Policy: Turn off multicast name resolution'],
    ['NetBIOS over TCP/IP', 'Same problem as LLMNR', 'Network adapter settings or DHCP option'],
    ['Unsigned SMB', 'File traffic could be changed in transit', 'Group Policy: require SMB signing'],
    ['Office macros from the internet', 'Main way harmful documents run code', 'Blocked by default since 2022, keep it that way with policy']])}
''', kw=['legacy protocols', 'SMBv1', 'PowerShell 2.0', 'LLMNR', 'NetBIOS', 'SMB signing', 'Windows 11 24H2', 'macros', 'Mark of the Web'])

K.lesson('asr', 'Attack surface reduction rules and app control', f'''
{talk('Microsoft Defender includes attack surface reduction rules, or ASR rules. Each one blocks a behaviour that normal work rarely needs but harmful files often use, such as Office starting another program, scripts launching downloaded files, or any program reading the memory of LSASS. Every rule has an audit mode, which only records what it would have blocked, a warn mode, and a block mode. Turn rules on in audit first, look at what they would have blocked for a few weeks, add narrow exclusions for real business tools, then switch to block. App control goes further: with App Control for Business, also called WDAC, or the older AppLocker, only approved programs may run at all. It takes planning, but it stops a huge share of harmful software.')}
{run('asr_rollout')}
{show('ASR rules with PowerShell', ASR, {2: 'Audit mode only records. Nothing is blocked yet.', 4: 'Shows the rule IDs and the action for each.', 6: 'Enabled means block.'}, 'powershell')}
{versus('Ways to limit what runs', ['', 'ASR rules', 'AppLocker', 'App Control for Business (WDAC)'], [
    ['What it controls', 'Specific risky behaviours', 'Which programs and scripts users may run', 'Which code may run on the whole system'],
    ['Effort', 'Low', 'Medium', 'Higher'],
    ['Strength', 'Good', 'Good', 'Strongest'],
    ['Start with', 'Audit mode', 'Audit mode', 'Audit mode with a base policy']],
    'Start with ASR rules, then move high value computers to app control.')}
''', kw=['attack surface reduction', 'ASR rules', 'audit mode', 'warn mode', 'block mode', 'Defender event 1121', 'Defender event 1122', 'App Control for Business', 'WDAC', 'AppLocker', 'allow listing'])

K.lesson('users', 'Standard users, UAC, encryption and the firewall', f'''
{talk('Daily work should happen in a standard user account, not an admin one. If something harmful runs, it then has only the user’s limited rights. Admins should use a separate account for admin work, and User Account Control should stay on. Windows LAPS, from chapter 1.1, gives each computer its own local admin password. BitLocker encrypts the disk, so a lost or stolen laptop does not expose its files, and its recovery keys should be saved to Entra ID or Active Directory. Windows 11 requires TPM 2.0 and supports Secure Boot, which together protect the start up process. Keep Windows Defender Firewall on for all three profiles, with inbound blocked unless a rule allows it, and never expose remote desktop directly to the internet. Use a VPN or a remote desktop gateway with multi factor sign in.')}
{show('Firewall, old features and BitLocker with PowerShell', FIREWALL, {2: 'All three profiles on, incoming traffic blocked unless allowed.', 5: 'Removes SMBv1.', 6: 'Removes PowerShell 2.0.', 8: 'ProtectionStatus On means the disk is encrypted and protected.'}, 'powershell')}
{run('exposure')}
''', kw=['standard user', 'least privilege', 'UAC', 'separate admin account', 'BitLocker', 'TPM 2.0', 'Secure Boot', 'recovery key', 'Windows Defender Firewall', 'Set-NetFirewallProfile', 'RDP gateway', 'VPN'])

K.lesson('logging', 'Logging and detection on Windows', f'''
{talk('Windows records a great deal, but some of the most useful logging is off by default. Turn on the advanced audit policy recommended in the baseline, include the command line in process creation events (4688), and turn on PowerShell script block logging, which records the scripts that actually run as event 4104. Send the logs to a central SIEM, because clearing the local security log is a common step after a break in, and that itself is event 1102. Sysmon, covered in chapter 2.2, adds even richer detail. Microsoft Defender’s own events show ASR blocks (1121) and audits (1122).')}
{run('events')}
{detect('Windows signals', [
    ['Many failed sign ins (4625) for one account', 'Security log, SIEM', 'Check the source, lock or reset if needed'],
    ['New user created (4720) and added to a group (4732)', 'Security log', 'Match against a ticket, remove if unplanned'],
    ['New service installed (7045)', 'System log', 'Check the program path and who installed it'],
    ['New scheduled task (4698)', 'Security log', 'Check the command it runs'],
    ['Security log cleared (1102)', 'Security log, SIEM keeps a copy', 'Treat as high priority'],
    ['PowerShell script blocks with unusual content (4104)', 'PowerShell Operational log', 'Review the script and the user'],
    ['ASR rule blocks (1121)', 'Defender Operational log, Defender portal', 'Find which file or email triggered it']])}
{attck([
    ['Phishing: spearphishing attachment (T1566.001)', 'Prevent: Mark of the Web macro block, ASR rules. Detect: ASR events, email filtering.'],
    ['User execution: malicious file (T1204.002)', 'Prevent: app control, standard users.'],
    ['Command and scripting interpreter: PowerShell (T1059.001)', 'Prevent: remove PowerShell 2.0, constrained language. Detect: event 4104.'],
    ['Remote services: remote desktop (T1021.001)', 'Prevent: no RDP from the internet, NLA, gateway with MFA. Detect: 4624 logon type 10.'],
    ['Create or modify system process: Windows service (T1543.003)', 'Detect: event 7045.'],
    ['Scheduled task (T1053.005)', 'Detect: event 4698.'],
    ['Indicator removal: clear Windows event logs (T1070.001)', 'Detect: event 1102, central log copies.']])}
''', kw=['Windows logging', 'advanced audit policy', 'auditpol', 'event 4688', 'command line logging', 'script block logging', 'event 4104', 'event 4625', 'event 4720', 'event 4732', 'event 7045', 'event 4698', 'event 1102', 'SIEM', 'T1566.001', 'T1204.002', 'T1059.001', 'T1021.001', 'T1543.003', 'T1053.005', 'T1070.001'])

K.lesson('setup', 'Setting it up: a hardened practice Windows machine', f'''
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
''', kw=['setup', 'Windows 11 evaluation', 'Evaluation Center', 'Hyper-V', 'VirtualBox', 'Security Compliance Toolkit', 'Policy Analyzer', 'LGPO', 'auditpol', 'Event Viewer', 'EICAR'])

K.lesson('teams', 'Red, Blue and Purple on Windows computers', f'''
{teams('With written permission, checks laptops and servers against the baseline, looks for missing patches, old protocols, local admin rights and exposed remote desktop, and reports what one compromised laptop could reach.',
       'Applies the baseline through Group Policy or Intune, runs monthly patch rings, removes SMBv1 and PowerShell 2.0, rolls out ASR rules and app control, keeps users standard, encrypts with BitLocker and sends logs to the SIEM.',
       'Uses harmless test files such as EICAR and Microsoft’s own ASR test pages to confirm each layer blocks and alerts, and tracks which ASR rules move from audit to block each quarter.')}
''', kw=['red team', 'blue team', 'purple team', 'ASR test', 'EICAR'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner keeps Windows updated and uses a standard account. A student applies a baseline to one machine and reads the security log. A professional manages baselines, patch rings and ASR rules for a whole company. An expert runs app control everywhere and treats every computer as if it could be lost tomorrow.')}
{ladder(
    '<p>Updates on, standard user, Defender and firewall on, BitLocker on.</p>',
    '<p>Microsoft or CIS baseline, Policy Analyzer, SMBv1 and PowerShell 2.0 removed, macros from the internet blocked.</p>',
    '<p>Patch rings, ASR rules moved from audit to block, LAPS, Credential Guard, script block logging into a SIEM.</p>',
    '<p>App Control for Business across the fleet, privileged access workstations, measured boot and device health checks.</p>')}
{grow('Explain why patches and standard accounts matter.', 'Harden and check a Windows machine yourself.', 'Run Windows hardening across a whole company.')}
''', kw=['beginner', 'expert', 'privileged access workstation'])

K.lesson('recap', 'Chapter summary', f'''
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
