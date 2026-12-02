# Identity 2.1: Active Directory and Entra ID defence. Checked against Microsoft Learn on the enterprise access model
# (which replaced the older tier model and ESAE guidance), privileged access workstations, the Protected Users group
# (no NTLM, no DES or RC4 in Kerberos pre-authentication, no delegation, 4 hour TGT lifetime), group Managed Service
# Accounts (passwords changed automatically, every 30 days by default), Windows LAPS, resetting the krbtgt account
# password twice after a compromise, the security audit events 4624, 4625, 4662, 4728, 4732, 4740, 4756, 4768, 4769
# (ticket encryption type 0x17 for RC4) and 4771, Microsoft Defender for Identity, Microsoft Entra Privileged Identity
# Management and Conditional Access, the PingCastle and Purple Knight assessment tools and BloodHound Community Edition
# used by defenders to find attack paths, reporting on Maersk's recovery from NotPetya in 2017 (a domain controller
# in Ghana that was offline during a power cut) and the US Senate testimony on Colonial Pipeline in 2021 (a legacy VPN
# account without multi factor authentication), and the MITRE ATT&CK entries T1558.003, T1558.004, T1003.006,
# T1558.001, T1078.002 and T1098.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-ad')
K = Kit()

K.code('tier_check', r'''
# Find sign ins that break the tier rule: an account must not sign in to a computer of a lower tier (made up events)
account_tier = {"da_asha": 0, "srv_ravi": 1, "hd_meena": 2}
host_tier = {"DC01": 0, "APP07": 1, "LAPTOP-114": 2}
signins = [("da_asha", "DC01"), ("srv_ravi", "APP07"), ("da_asha", "LAPTOP-114"), ("hd_meena", "LAPTOP-114"), ("srv_ravi", "LAPTOP-114")]
for acct, host in signins:
    a, h = account_tier[acct], host_tier[host]
    if a < h:
        print(f"VIOLATION {acct} (Tier {a}) signed in to {host} (Tier {h}) -> block with policy, reset {acct}'s password")
    else:
        print(f"ok        {acct} on {host}")
''')

K.code('rc4_tickets', r'''
# Service tickets (event 4769) that still use old RC4 encryption point to service accounts worth fixing (made up events)
ENC = {"0x12": "AES256", "0x11": "AES128", "0x17": "RC4"}
events = [("svc_web", "0x12"), ("svc_sql", "0x17"), ("svc_sql", "0x17"), ("svc_backup", "0x12"), ("svc_print", "0x17")]
pwd_age_days = {"svc_web": 25, "svc_sql": 2190, "svc_backup": 12, "svc_print": 900}
seen = {}
for acct, enc in events:
    seen.setdefault(acct, set()).add(ENC[enc])
for acct, encs in seen.items():
    tips = []
    if "RC4" in encs:
        tips.append("allow AES only")
    if pwd_age_days[acct] > 365:
        tips.append(f"password is {pwd_age_days[acct]} days old, move to a gMSA")
    print(f"{acct:11} {sorted(encs)} {'-> ' + ', '.join(tips) if tips else 'fine'}")
''')

K.code('group_watch', r'''
# Compare privileged group members today with yesterday, a simple but very useful daily check (made up data)
yesterday = {"Domain Admins": {"da_asha", "da_kiran"}, "Enterprise Admins": {"da_asha"}, "Backup Operators": {"svc_backup"}}
today = {"Domain Admins": {"da_asha", "da_kiran", "temp_vendor"}, "Enterprise Admins": {"da_asha"}, "Backup Operators": set()}
for group in yesterday:
    added, removed = today[group] - yesterday[group], yesterday[group] - today[group]
    for m in sorted(added):
        print(f"ALERT {group}: {m} added -> check the change ticket now")
    for m in sorted(removed):
        print(f"note  {group}: {m} removed")
print("Ideally Domain Admins is empty most of the time, with rights granted just in time.")
''')

K.code('paths', r'''
# Find the shortest path from an ordinary account to Domain Admins in a small made up graph, so defenders can cut it
from collections import deque

edges = {"hd_meena": [("member of", "Helpdesk")], "Helpdesk": [("admin to", "LAPTOP-114")],
         "LAPTOP-114": [("session of", "da_asha")], "da_asha": [("member of", "Domain Admins")],
         "srv_ravi": [("member of", "Server Admins")], "Server Admins": [("admin to", "APP07")]}

def shortest(start, goal):
    q, seen = deque([[start]]), {start}
    while q:
        path = q.popleft()
        if path[-1] == goal:
            return path
        for rel, nxt in edges.get(path[-1], []):
            if nxt not in seen:
                seen.add(nxt)
                q.append(path + [nxt])

p = shortest("hd_meena", "Domain Admins")
print(" -> ".join(p))
print("Cut it: da_asha must never sign in to a Tier 2 laptop. Then the path disappears.")
print("srv_ravi to Domain Admins:", shortest("srv_ravi", "Domain Admins"))
''')

K.code('stale', r'''
# Find stale and risky accounts to disable (made up directory export, report date 2026-12-02)
import datetime

today = datetime.date(2026, 12, 2)
users = [("asha", "2026-11-30", False), ("old_intern", "2026-03-01", False), ("svc_legacy", "2024-07-15", True),
         ("ravi", "2026-12-01", False), ("vpn_test", "2025-01-10", True)]
for name, last, never_expires in users:
    idle = (today - datetime.date.fromisoformat(last)).days
    flags = []
    if idle > 90:
        flags.append(f"idle {idle} days")
    if never_expires:
        flags.append("password never expires")
    if flags:
        print(f"{name:11} {', '.join(flags)} -> review and disable")
''')

GMSA = '''# PowerShell on a domain controller or admin workstation (ActiveDirectory module)
# 1. One time per domain: create the KDS root key that gMSAs need
Add-KdsRootKey -EffectiveImmediately
# 2. Create a gMSA that only the web servers group may use
New-ADServiceAccount -Name svc_web -DNSHostName svc_web.corp.example -PrincipalsAllowedToRetrieveManagedPassword "Web Servers"
# 3. On a web server: install it and test it
Install-ADServiceAccount -Identity svc_web
Test-ADServiceAccount -Identity svc_web
# 4. Put admin accounts in Protected Users
Add-ADGroupMember -Identity "Protected Users" -Members da_asha'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why Active Directory is the crown jewels', f'''
{talk('In most companies, Active Directory, or its cloud partner Microsoft Entra ID, decides who everyone is and what they may do. It holds every user account, every computer account and the admin groups that control them all. That makes it the most valuable target in the network: whoever controls Active Directory controls everything joined to it. Two stories show what is at stake. In 2017 the NotPetya malware wiped thousands of computers at the shipping company Maersk, including its domain controllers. Recovery depended on a single domain controller in Ghana that had been offline during a power cut, and was flown to the UK to rebuild the directory. In 2021 the Colonial Pipeline ransomware attack began with the password of an old VPN account that had no multi factor sign in. Identity was the way in, and identity was the way back.')}
{risk('If attackers control a privileged account or the directory itself, they can create accounts, read every password hash, push software to every computer and stay hidden for a long time. Weak service account passwords, admins signing in to ordinary laptops, old protocols and stale accounts make this far easier.')}
{wwh('Active Directory defence means protecting the accounts, computers and settings that control identity, and watching them closely.',
     'Control of the directory means control of the whole company, so it is the main target of ransomware groups.',
     'Use a tier model with privileged access workstations, few and just in time admins, Protected Users, gMSAs, LAPS, AES only Kerberos, regular health checks, offline backups and close monitoring of privileged groups and Kerberos events.')}
{viz('ehtier')}
''', kw=['Active Directory', 'Entra ID', 'Azure AD', 'domain controller', 'identity', 'crown jewels', 'Maersk', 'NotPetya', 'Colonial Pipeline', 'VPN account', 'MFA'])

K.lesson('tiers', 'The tier model and privileged access', f'''
{talk('The tier model sorts computers and admin accounts into levels. Tier 0 is identity itself: domain controllers, Entra Connect servers, certificate servers and anything that can control them. Tier 1 is servers and applications. Tier 2 is user devices. The golden rule is that an account only signs in to computers of its own tier, because signing in leaves credentials in memory, and a Tier 0 password on a Tier 2 laptop is only as safe as that laptop. Microsoft now describes the same idea as the enterprise access model, with a control plane, a management plane and a data and workload plane, but the rule is the same. Tier 0 admins work from privileged access workstations, which are locked down computers used only for admin work, with no email or web browsing.')}
{run('tier_check')}
{run('paths')}
{table(['Tier', 'Contains', 'Admins sign in from'], [
    ['Tier 0 (control plane)', 'Domain controllers, Entra Connect, AD CS, identity backups', 'Tier 0 privileged access workstations only'],
    ['Tier 1 (management and workloads)', 'Application, database and file servers', 'Tier 1 admin workstations or jump hosts'],
    ['Tier 2 (user access)', 'Laptops, desktops, printers', 'Helpdesk tools, not Tier 0 or Tier 1 accounts']])}
''', kw=['tier model', 'Tier 0', 'enterprise access model', 'control plane', 'privileged access workstation', 'PAW', 'jump host', 'credential exposure', 'attack paths', 'BloodHound'])

K.lesson('accounts', 'Fewer, safer privileged accounts', f'''
{talk('The fewer powerful accounts exist, the fewer can be stolen. Keep Domain Admins and Enterprise Admins almost empty, and give rights just in time, for example with Microsoft Entra Privileged Identity Management on the cloud side. Every admin has a separate admin account, used only for admin work, with phishing resistant multi factor sign in where possible. Put admin accounts in the Protected Users group, which stops NTLM, old encryption and delegation for them, and limits their Kerberos tickets to 4 hours. Mark them as sensitive so they cannot be delegated. Remove or disable stale accounts, especially old VPN and test accounts, because Colonial Pipeline showed how a forgotten account can open the door.')}
{run('stale')}
{run('group_watch')}
{steps('Cleaning up privileged access', ['List members of Domain Admins, Enterprise Admins, Schema Admins, Administrators, Account Operators and Backup Operators.',
       'Remove everyone who does not need the right every day, and grant it just in time instead.',
       'Give each remaining admin a separate admin account with strong multi factor sign in.',
       'Add admin accounts to Protected Users and mark them as sensitive and not delegable.',
       'Alert on every change to these groups and review them every month.'])}
''', kw=['privileged accounts', 'Domain Admins', 'Enterprise Admins', 'just in time', 'Privileged Identity Management', 'PIM', 'Protected Users', 'account is sensitive and cannot be delegated', 'stale accounts', 'separate admin account', 'phishing resistant MFA'])

K.lesson('kerberos', 'Service accounts and Kerberos hygiene', f'''
{talk('Kerberos is the sign in system inside Active Directory. Any signed in user can ask for a ticket to a service, and part of that ticket is protected with the service account’s password. If that password is short or old, it can be guessed offline, which is why weak service account passwords are a well known risk. The defence is to remove the weakness. Use group Managed Service Accounts, or gMSAs, whose passwords are long, random and changed automatically, every 30 days by default. Allow only AES encryption, and watch for old RC4 tickets, which show up as encryption type 0x17 in event 4769. Make sure no account has the setting that turns off Kerberos pre authentication. If a domain was ever fully compromised, reset the krbtgt account’s password twice, with time for replication in between, as Microsoft advises.')}
{run('rc4_tickets')}
{show('gMSAs and Protected Users with PowerShell', GMSA, {3: 'Needed once per domain before the first gMSA.', 5: 'Only computers in the Web Servers group can fetch this account’s password.', 8: 'Returns True when the server can use the account.', 10: 'Protected Users turns off NTLM, RC4 and delegation for this admin.'}, 'powershell')}
{versus('Service account choices', ['', 'Normal user account', 'gMSA'], [
    ['Password length', 'Whatever a person chose', 'Long and random'],
    ['Password changes', 'Often never', 'Automatically, every 30 days by default'],
    ['Who can use it', 'Anyone who knows the password', 'Only computers you name'],
    ['Offline guessing risk', 'High if the password is weak', 'Very low']],
    'Move every service you can to a gMSA.')}
''', kw=['Kerberos', 'service accounts', 'service tickets', 'gMSA', 'group Managed Service Account', 'KDS root key', 'AES', 'RC4', 'event 4769', '0x17', 'pre authentication', 'krbtgt', 'reset twice'])

K.lesson('hygiene', 'Directory health checks and safe protocols', f'''
{talk('Active Directory gathers years of small mistakes: old accounts, odd permissions, forgotten trusts and weak settings. Free assessment tools find them quickly. PingCastle and Purple Knight produce a health report with a risk score and a list of fixes. BloodHound Community Edition draws the paths from ordinary accounts to admin rights, so defenders can cut the links before anyone else finds them. Microsoft Defender for Identity watches domain controller traffic and raises alerts for suspicious behaviour. Alongside these, tighten protocols: reduce and then block NTLM where possible, require SMB signing and LDAP signing with channel binding, and use Windows LAPS for local admin passwords.')}
{table(['Tool', 'What it gives defenders', 'Cost'], [
    ['PingCastle', 'Health check report and risk score for a domain', 'Free basic edition'],
    ['Purple Knight', 'Security indicators for AD and Entra ID', 'Free'],
    ['BloodHound Community Edition', 'Graph of attack paths to admin rights', 'Free and open source'],
    ['Microsoft Defender for Identity', 'Alerts from domain controller activity', 'Part of Microsoft 365 E5 and similar plans'],
    ['Windows LAPS', 'Unique local admin password per computer', 'Built into Windows']])}
{note('Run assessment tools only on directories you look after, with your organisation’s approval, and treat the reports as sensitive, because they are a map of your weak spots.', 'warn')}
''', kw=['PingCastle', 'Purple Knight', 'BloodHound', 'Defender for Identity', 'NTLM', 'LDAP signing', 'channel binding', 'SMB signing', 'LAPS', 'AD health check', 'attack path management'])

K.lesson('cloud', 'Entra ID: the cloud side of identity', f'''
{talk('Most companies now use Microsoft Entra ID, which was called Azure AD, alongside Active Directory, kept in step by Entra Connect. Treat the Entra Connect server as Tier 0, because it can change identities in both places. In the cloud, the key controls are Conditional Access policies, which decide when sign in is allowed and when multi factor sign in is needed, blocking old sign in methods that cannot do multi factor, phishing resistant methods such as passkeys and FIDO2 keys for admins, Privileged Identity Management for just in time admin roles, and sign in risk alerts. Keep a couple of emergency access accounts, sometimes called break glass accounts, excluded from normal policies but watched very closely.')}
{table(['Control', 'What it does'], [
    ['Conditional Access', 'Rules for when sign in is allowed and when MFA is required'],
    ['Block legacy authentication', 'Stops old protocols that cannot do MFA'],
    ['Phishing resistant MFA', 'Passkeys, FIDO2 keys or Windows Hello for Business for admins'],
    ['Privileged Identity Management', 'Admin roles granted just in time, with approval and expiry'],
    ['Emergency access accounts', 'Two cloud only accounts for when everything else fails, with alerts on any use'],
    ['Entra Connect server as Tier 0', 'Protected like a domain controller']])}
''', kw=['Entra ID', 'Azure AD', 'Entra Connect', 'hybrid identity', 'Conditional Access', 'legacy authentication', 'passkeys', 'FIDO2', 'PIM', 'break glass accounts', 'emergency access'])

K.lesson('recover', 'Backups and recovery for identity', f'''
{talk('Maersk’s story shows that the most important identity control may be a good backup. Keep regular backups of at least two domain controllers per domain, including the system state, and keep at least one copy offline or immutable, so ransomware cannot reach it. Turn on the Active Directory Recycle Bin so deleted objects can be restored quickly. Write down and practise a forest recovery plan, because restoring a directory is unlike restoring a normal server, and practise it in an isolated lab at least once a year.')}
{steps('An identity recovery plan', ['Back up the system state of at least two domain controllers per domain, every day.',
       'Keep one copy offline or immutable, and test that it restores.',
       'Turn on the AD Recycle Bin.',
       'Document the forest recovery steps and who does what.',
       'Practise the recovery in an isolated lab and time it.'])}
''', kw=['backup', 'system state', 'offline backup', 'immutable backup', 'AD Recycle Bin', 'forest recovery', 'Maersk', 'disaster recovery'])

K.lesson('detect', 'Detecting attacks on identity', f'''
{talk('Watch privileged groups, Kerberos and sign ins. Any change to Domain Admins or other privileged groups should alert at once. Many failed Kerberos pre authentication events (4771) or account lockouts (4740) can show password guessing across many accounts. A burst of service ticket requests (4769) from one user, especially with RC4, deserves a look. Directory replication requests from a computer that is not a domain controller (seen in event 4662 or by Defender for Identity) are a serious sign. Honey accounts, described in chapter 1.1, work very well in Active Directory too.')}
{detect('Identity signals', [
    ['Member added to a privileged group (4728, 4732, 4756)', 'Domain controller security log, SIEM', 'Check the change ticket at once'],
    ['Many 4771 or 4625 failures across many accounts', 'Domain controllers', 'Look for password spraying, block the source'],
    ['Burst of 4769 requests with RC4 from one user', 'Domain controllers', 'Check the user and the service accounts involved'],
    ['Replication request from a non domain controller', 'Event 4662, Defender for Identity', 'Treat as a critical incident'],
    ['Tier 0 account signing in to a lower tier (4624)', 'Workstation and server logs', 'Block with policy, reset the password'],
    ['Sign in to a honey account', 'Domain controllers', 'High confidence alert']])}
{attck([
    ['Steal or forge Kerberos tickets: Kerberoasting (T1558.003)', 'Prevent: gMSAs, AES only. Detect: 4769 bursts and RC4.'],
    ['AS-REP roasting (T1558.004)', 'Prevent: keep pre authentication required for every account.'],
    ['OS credential dumping: DCSync (T1003.006)', 'Prevent: limit replication rights. Detect: 4662, Defender for Identity.'],
    ['Golden ticket (T1558.001)', 'Prevent: protect Tier 0. Respond: reset krbtgt twice.'],
    ['Valid accounts: domain accounts (T1078.002)', 'Prevent: MFA, stale account cleanup. Detect: unusual sign ins.'],
    ['Account manipulation (T1098)', 'Detect: privileged group change alerts.']])}
''', kw=['detection', 'event 4728', 'event 4732', 'event 4756', 'event 4771', 'event 4740', 'event 4769', 'event 4662', 'password spraying', 'DCSync', 'Kerberoasting', 'golden ticket', 'T1558.003', 'T1558.004', 'T1003.006', 'T1558.001', 'T1078.002', 'T1098'])

K.lesson('setup', 'Setting it up: a practice domain', f'''
{setup('Build a small practice domain in virtual machines', [
    ['Machines', 'Download the free Windows Server evaluation from the Microsoft Evaluation Center and create two virtual machines: one domain controller and one member server. Add a Windows 11 evaluation client.'],
    ['Create the domain', 'On the server: <code>Install-WindowsFeature AD-Domain-Services -IncludeManagementTools</code> then <code>Install-ADDSForest -DomainName lab.example</code>.'],
    ['Tiers', 'Create organisational units for Tier 0, Tier 1 and Tier 2, with separate admin accounts and groups for each.'],
    ['Block sign in to lower tiers', 'With Group Policy, use the user rights “Deny log on locally” and “Deny log on through Remote Desktop Services” so Tier 0 groups cannot sign in to Tier 1 and Tier 2 computers.'],
    ['gMSA and Protected Users', 'Run the PowerShell from this chapter, then check with <code>Get-ADServiceAccount svc_web</code>.'],
    ['Windows LAPS', 'Run <code>Update-LapsADSchema</code>, set the LAPS Group Policy, and read a password with <code>Get-LapsADPassword</code>.'],
    ['Health check', 'Run PingCastle or Purple Knight against your lab domain and fix the top findings.']])}
{lab('Inside your lab domain only: add a test account to Domain Admins and find event 4728 on the domain controller. Then try to sign in to the Windows 11 client with a Tier 0 account and confirm the deny policy refuses it.')}
''', kw=['setup', 'Windows Server evaluation', 'Install-ADDSForest', 'organisational units', 'Deny log on locally', 'Group Policy', 'Get-ADServiceAccount', 'Update-LapsADSchema', 'PingCastle', 'lab'])

K.lesson('teams', 'Red, Blue and Purple on identity', f'''
{teams('With written permission, maps attack paths in the directory, checks for weak service accounts, stale accounts and tier breaks, and shows how far one ordinary account could reach.',
       'Builds the tier model and privileged access workstations, empties standing admin groups, moves services to gMSAs, enforces AES and MFA, runs health checks, keeps offline backups and alerts on privileged changes.',
       'Agrees safe tests such as adding a test account to a watched group or signing in to a honey account, measures how fast the SOC responds, and re-runs BloodHound after each fix to confirm paths are gone.')}
''', kw=['red team', 'blue team', 'purple team', 'attack path'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that admin accounts are precious and need MFA. A student builds a lab domain and applies tiers. A professional runs a real directory with few admins, gMSAs, health checks and alerting. An expert designs identity across cloud and on premises so that no single stolen account can reach everything.')}
{ladder(
    '<p>Separate admin accounts, MFA, no admin sign in on ordinary laptops.</p>',
    '<p>Tier model, Protected Users, gMSAs, LAPS, AES only Kerberos, privileged group alerts.</p>',
    '<p>Privileged access workstations, PingCastle and BloodHound reviews, Defender for Identity, tested forest recovery.</p>',
    '<p>Enterprise access model across Entra ID and AD, just in time everything, phishing resistant sign in for all admins.</p>')}
{grow('Explain why identity is the main target.', 'Harden and watch a lab directory.', 'Run identity defence for a whole company.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: whoever controls the directory controls the company. Maersk 2017 recovered from one offline DC. Colonial Pipeline 2021 began with an old VPN account without MFA.',
    '<b>Tiers</b>: Tier 0, 1, 2. Never sign in to a lower tier. Privileged access workstations for Tier 0.',
    '<b>Accounts</b>: near empty admin groups, just in time rights, separate admin accounts, Protected Users, stale account cleanup.',
    '<b>Kerberos</b>: gMSAs, AES only, watch RC4 (0x17 in 4769), pre authentication always on, krbtgt reset twice after compromise.',
    '<b>Health</b>: PingCastle, Purple Knight, BloodHound CE, Defender for Identity, LDAP and SMB signing, less NTLM.',
    '<b>Cloud and recovery</b>: Conditional Access, PIM, phishing resistant MFA, Entra Connect as Tier 0, offline DC backups and practised forest recovery.'],
    'Identity 2.2: endpoint monitoring with Sysmon, EDR and osquery.')}
{files('Two tasks: a tier rule checker and a privileged group change finder.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why is Active Directory such a valuable target?', ['It stores photos', 'It controls who everyone is and what they may do', 'It runs the printers only', 'It is slow'], 1, 'Identity.', 'Control of AD means control of joined computers.')
K.quiz('e', 'Should a domain admin read email on their admin account?', ['Yes', 'No, admin accounts are only for admin work', 'Only on Fridays', 'Only on phones'], 1, 'Separate accounts.', 'Email and browsing bring risk.')
K.quiz('e', 'What made the Colonial Pipeline attack possible in 2021?', ['A zero day', 'A legacy VPN account password without MFA', 'A broken firewall', 'A power cut'], 1, 'Old account.', 'Stale accounts and missing MFA are common doors.')
K.quiz('e', 'What is a privileged access workstation?', ['A gaming PC', 'A locked down computer used only for admin work', 'A shared laptop', 'A printer'], 1, 'Admin only.', 'No email or browsing on it.')
K.quiz('m', 'What is the tier model’s golden rule?', ['Admins sign in anywhere', 'Accounts sign in only to computers of their own tier', 'Tier 2 controls Tier 0', 'No tiers for servers'], 1, 'Same tier.', 'Signing in lower leaves credentials on weaker machines.')
K.quiz('m', 'What does the Protected Users group do for its members?', ['Gives more rights', 'Stops NTLM, old encryption and delegation, and shortens ticket life to 4 hours', 'Hides the account', 'Removes MFA'], 1, 'Hardening for admins.', 'Use it for admin accounts.')
K.quiz('m', 'How often does a gMSA password change by default?', ['Never', 'Every 30 days, automatically', 'Every day by hand', 'Every 10 years'], 1, 'Automatic.', 'And the password is long and random.')
K.quiz('m', 'What does encryption type 0x17 in event 4769 mean?', ['AES256', 'RC4', 'DES', 'No encryption'], 1, 'Old cipher.', 'Move services to AES only.')
K.quiz('m', 'Which tool draws attack paths to admin rights for defenders?', ['Notepad', 'BloodHound Community Edition', 'Paint', 'ping'], 1, 'Graph.', 'Cut the paths it shows.')
K.quiz('h', 'After a full domain compromise, what does Microsoft advise for the krbtgt account?', ['Delete it', 'Reset its password twice, with replication time in between', 'Rename it', 'Nothing'], 1, 'Twice.', 'This invalidates forged tickets.')
K.quiz('h', 'Which event shows a member added to a global security group?', ['4728', '4624', '4104', '7045'], 0, 'Group change.', '4732 is local, 4756 universal.')
K.quiz('h', 'Why treat the Entra Connect server as Tier 0?', ['It is old', 'It can change identities on premises and in the cloud', 'It is a printer', 'It has no admin'], 1, 'Sync.', 'Protect it like a domain controller.')
K.quiz('x', 'How did Maersk rebuild its directory after NotPetya?', ['From the cloud', 'From a domain controller in Ghana that had been offline during a power cut', 'It did not', 'From printouts'], 1, 'Lucky outage.', 'Offline backups make luck unnecessary.')
K.quiz('x', 'Which is a serious sign of a DCSync style attack?', ['A user printing', 'Directory replication requested by a computer that is not a domain controller', 'A password change', 'A new laptop'], 1, 'Replication.', 'Event 4662 or Defender for Identity can show it.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Domain Admins has 12 members and the team cuts it to 3. How many were removed?', '9', '12 &minus; 3.', ['Before: 12.', 'After: 3.', eq('9 removed')], check=9)
K.calc('e', 'A Protected Users ticket lasts 4 hours. How many minutes is that?', '240', '4 &times; 60.', ['Hours: 4.', 'Minutes per hour: 60.', eq('240 minutes')], check=240)
K.calc('e', 'Of 80 service accounts, 20 are gMSAs. What percent are gMSAs?', '25', '20 / 80.', ['gMSAs: 20.', '/ 80 = 0.25.', eq('25%')], check=25)
K.calc('m', 'A gMSA password changes every 30 days. How many changes in a 365 day year? Round down.', '12', '365 / 30.', ['365 / 30 = 12.17.', 'Whole changes only.', eq('12')], check=12)
K.calc('m', 'A stale account policy disables accounts idle more than 90 days. An account last signed in on 1 March 2026. On 2 December 2026, how many days idle?', '276', 'Count the days.', ['From 1 March to 1 December: 275 days.', 'Plus 1 day.', eq('276 days')], check=(__import__('datetime').date(2026, 12, 2) - __import__('datetime').date(2026, 3, 1)).days)
K.calc('m', 'PingCastle risk score dropped from 85 to 34 after fixes. By how many points?', '51', '85 &minus; 34.', ['Before: 85.', 'After: 34.', eq('51 points lower')], check=51)
K.calc('h', 'BloodHound shows 37 users with a path to Domain Admins. After one admin stops signing in to laptops, 5 remain. What percent of those users lost their path? Round to a whole number.', '86', '(37 &minus; 5) / 37.', ['Users who lost a path: 37 &minus; 5 = 32.', '32 / 37 &asymp; 0.8649.', eq('&asymp; 86%')], check=round(32 / 37 * 100))
K.calc('h', '2 domain controllers per domain are backed up daily. A company has 3 domains. How many DC backups per week?', '42', '2 &times; 3 &times; 7.', ['Per day: 2 &times; 3 = 6.', 'Days: 7.', eq('42 backups')], check=42)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('tierrule', 'e', 'A tier rule checker',
         '<p>Write <code>violations(signins, acct_tier, host_tier)</code>. signins is a list of (account, host) pairs. Return a list of the pairs, in order, where the account’s tier number is lower than the host’s tier number (for example a Tier 0 account on a Tier 2 host).</p>',
         '''
def violations(signins, acct_tier, host_tier):
    # your code here
    pass
''', [('violations([("a", "dc"), ("a", "pc")], {"a": 0}, {"dc": 0, "pc": 2})', [('a', 'pc')]),
      ('violations([("h", "pc")], {"h": 2}, {"pc": 2})', []),
      ('violations([("s", "pc"), ("s", "app")], {"s": 1}, {"pc": 2, "app": 1})', [('s', 'pc')])],
         '''
def violations(signins, acct_tier, host_tier):
    return [(a, h) for a, h in signins if acct_tier[a] < host_tier[h]]
''', 'Compare the two tier numbers for each pair.', '<p>Policies block these sign ins, and this check finds any that slip through.</p>')
K.assign('groupdiff', 'm', 'A privileged group change finder',
         '<p>Write <code>added(before, after)</code>. Both map group names to sets of members. Return a sorted list of strings <code>"group:member"</code> for every member present in after but not in before. Groups missing from before count as empty.</p>',
         '''
def added(before, after):
    # your code here
    pass
''', [('added({"DA": {"a"}}, {"DA": {"a", "b"}})', ['DA:b']),
      ('added({"DA": {"a"}}, {"DA": {"a"}})', []),
      ('added({}, {"EA": {"x"}, "DA": {"y"}})', ['DA:y', 'EA:x'])],
         '''
def added(before, after):
    out = []
    for g, members in after.items():
        for m in members - before.get(g, set()):
            out.append(f"{g}:{m}")
    return sorted(out)
''', 'Use set difference and dict.get with an empty set.', '<p>A daily diff like this catches many real intrusions.</p>')

K.must('Why', 'Control of AD or Entra ID means control of the company. Maersk 2017 offline DC recovery. Colonial Pipeline 2021 old VPN account without MFA.')
K.must('Tiers and admins', 'Tier 0, 1, 2 with no sign in to lower tiers, PAWs, near empty admin groups, just in time rights, separate admin accounts, Protected Users.')
K.must('Kerberos', 'gMSAs (30 day automatic rotation), AES only, RC4 0x17 in 4769, pre authentication on, krbtgt reset twice after compromise.')
K.must('Health and cloud', 'PingCastle, Purple Knight, BloodHound CE, Defender for Identity, LAPS, less NTLM, LDAP and SMB signing. Conditional Access, PIM, phishing resistant MFA, Entra Connect as Tier 0.')
K.must('Detect and recover', '4728, 4732, 4756, 4771, 4740, 4769, 4662, honey accounts. Offline DC backups, AD Recycle Bin, practised forest recovery.')

T = K.topic(
    slug='eh-ad', topic='eh-ad', step=(2, 'Directories and endpoints', 'eh-i2', 'Defending Active Directory and Entra ID, watching endpoints with Sysmon, EDR and osquery, and stopping malware.', 'Identity and endpoint defence'),
    title='Active Directory and Entra ID defence: tiers, privileged accounts, Kerberos hygiene, health checks and recovery', short='Active Directory defence', badge='2.1', minutes=90,
    lead='How defenders protect the identity system at the heart of most companies: the tier model, privileged access workstations, fewer and just in time admins, Protected Users, gMSAs and AES only Kerberos, health checks, Entra ID controls, detection and tested recovery.',
    desc='Active Directory defence, Entra ID, tier model, enterprise access model, privileged access workstation, Protected Users, gMSA, Kerberos, RC4, krbtgt, PingCastle, Purple Knight, BloodHound, Defender for Identity, Conditional Access, PIM, LAPS, forest recovery, Maersk NotPetya, Colonial Pipeline, event 4769, event 4728',
    summary='Why identity is the main target, tiers, privileged accounts, Kerberos hygiene, health checks, Entra ID, recovery, detection, setup and team roles.',
    keywords=['Active Directory', 'tier model', 'Protected Users', 'gMSA', 'PingCastle', 'Entra ID'],
    recap='<p>Separate tiers, keep admins few and just in time, use gMSAs and AES, check health often, guard Entra Connect, alert on privileged changes and keep offline backups.</p>',
    added='2026-12-02')
