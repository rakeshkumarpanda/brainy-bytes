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
<h3>The office that knows who everybody is</h3>
<p>In a town hall there is a room with the register of residents. In it there stands who lives in the town, who is married to whom, who has which passport. All the other offices ask there. Is this person called what they say? May they vote? If somebody could write in this register, then they would not have to break into any other office. They would enter themselves as the mayor, and on the next morning everybody would hold the door open for them.</p>
<p>In most companies this register is called Active Directory, and in the cloud Entra ID. Each person, each computer and each group is in it. When you log in in the morning, it is asked. When you open a folder, it is asked. It says yes or no, and everybody believes it.</p>
{risk('If attackers control a privileged account or the directory itself, they can create accounts, read every password hash, push software to every computer and stay hidden for a long time. Weak service account passwords, admins signing in to ordinary laptops, old protocols and stale accounts make this far easier.')}
{wwh('Active Directory defence means protecting the accounts, computers and settings that control identity, and watching them closely.',
     'Control of the directory means control of the whole company, so it is the main target of ransomware groups.',
     'Use a tier model with privileged access workstations, few and just in time admins, Protected Users, gMSAs, LAPS, AES only Kerberos, regular health checks, offline backups and close monitoring of privileged groups and Kerberos events.')}
<h3>The one copy in Ghana</h3>
<p>In 2017 the shipping company Maersk was hit by a program that destroyed everything it reached. Within a few hours thousands of computers were dead. That was bad, but computers can be bought. What was really bad was something else. All the copies of the register, around the whole world, had been destroyed at the same time. They mirrored each other, and so the destruction was mirrored as well.</p>
<p>Then somebody found one. In Ghana the power had failed at the right moment. The computer there had been off, and so it was the last one alive. Somebody carried it to Great Britain by aeroplane, and from it the company was put together again. The most important backup of a world-wide company was a power cut.</p>
<p>Think of this in the lesson about recovery.</p>
{viz('ehtier')}
<h3>May this key go into this room</h3>
<p>In the animation a domain administrator wants to log in to an ordinary laptop. They are allowed to do everything, so why not? Refused. Of all the things in this chapter this is the one that surprises people most. It is not a matter of the administrator being forbidden something. It is about the laptop. After logging in, it would know the most powerful key of the company.</p>
<p>Now change the computer to a domain controller, the same level, allowed. Then take the help desk account and let it go to an application server. Refused, but for the ordinary reason, it has no business there. So the rule applies in both directions. Each stays on their own floor.</p>
''', kw=['Active Directory', 'Entra ID', 'Azure AD', 'domain controller', 'identity', 'crown jewels', 'Maersk', 'NotPetya', 'Colonial Pipeline', 'VPN account', 'MFA'])

K.lesson('tiers', 'The tier model and privileged access', f'''
<h3>Three floors</h3>
<p>Imagine a bank with three floors. In the basement is the vault. On the ground floor are the offices. In front of it is the counter hall, which everybody may enter. Whoever works in the vault never takes their key up into the hall. Not even for a moment, not even to help. If they want to go to the hall, they lock the key away downstairs.</p>
<p>Tier 0 is the vault. The register itself, and everything that can change it. Tier 1 is the servers. Tier 2 is the laptops, on which people open emails.</p>
{table(['Tier', 'Contains', 'Admins sign in from'], [
    ['Tier 0 (control plane)', 'Domain controllers, Entra Connect, AD CS, identity backups', 'Tier 0 privileged access workstations only'],
    ['Tier 1 (management and workloads)', 'Application, database and file servers', 'Tier 1 admin workstations or jump hosts'],
    ['Tier 2 (user access)', 'Laptops, desktops, printers', 'Helpdesk tools, not Tier 0 or Tier 1 accounts']])}
<h3>What belongs in the vault without looking like it</h3>
<p>The first line contains some surprises. A backup server is a boring device. But whoever may restore the register from a copy may also restore a changed one. So it belongs in the vault. The same is true for the program that keeps the register in the cloud in step, and for the software that distributes updates to all computers. Whoever can put something onto the vault&rsquo;s computer is in the vault.</p>
{run('tier_check')}
<h3>Two violations on the same laptop</h3>
<p><code>da_asha</code> was on <code>LAPTOP-114</code>, and <code>srv_ravi</code> too. The help desk account <code>hd_meena</code> also, but she belongs there. Presumably it was like this. Something did not work, Meena could not get any further, Ravi came, then Asha came. Three helpful people around one laptop. And afterwards this laptop knew all three keys.</p>
{run('paths')}
<h3>The path that nobody planned</h3>
<p>The second program asks, &ldquo;How does one get from Meena to the vault?&rdquo; The answer is a chain. Meena belongs to the help desk. The help desk may administer laptop 114. On laptop 114 Asha has been. Asha belongs to the domain admins. Four steps, each one of them permitted by itself.</p>
<p>And then comes the most pleasant line of all: &ldquo;Cut it.&rdquo; If Asha never logs in there, then the chain is broken in the middle. Nobody has to be deprived of a right. Nobody has to buy anything. For Ravi&rsquo;s account there is no path, <code>None</code>.</p>
''', kw=['tier model', 'Tier 0', 'enterprise access model', 'control plane', 'privileged access workstation', 'PAW', 'jump host', 'credential exposure', 'attack paths', 'BloodHound'])

K.lesson('accounts', 'Fewer, safer privileged accounts', f'''
<h3>Keys that nobody has to have on them</h3>
<p>In a hotel there is a master key that opens every room. In good houses it lies in a glass box at the reception. Whoever needs it signs for it, takes it, and brings it back in the evening. Nobody has it on their key ring. Not because one mistrusts the manager, but because managers lose key rings too.</p>
{run('stale')}
<h3>Three sleeping accounts</h3>
<p><code>old_intern</code>, not used for 276 days. The traineeship was over in the spring. <code>svc_legacy</code>, 870 days, and the password never expires. <code>vpn_test</code>, 691 days, the same. Somebody wanted to test something two years ago.</p>
<p>It was precisely an account like the third that was at the beginning of the pipeline story in the chapter on networks. Nobody misses such an account when it is gone. And nobody notices it if one day somebody uses it. So first disable, not delete. If nobody complains for 30 days, then delete.</p>
{run('group_watch')}
<h3>Somebody has been added</h3>
<p><code>ALERT Domain Admins: temp_vendor added</code>. A supplier, temporarily, in the most powerful group of the company. Perhaps this was agreed. Then there is a ticket with a name and an end date. If there is no ticket, then one does not wait until tomorrow.</p>
<p>The last line of the program contains an idea that is new for many people. This group should be empty most of the time. If somebody needs the right, they get it for two hours. After that it goes away by itself. Then there is nothing to steal at night.</p>
{steps('Cleaning up privileged access', ['List members of Domain Admins, Enterprise Admins, Schema Admins, Administrators, Account Operators and Backup Operators.',
       'Remove everyone who does not need the right every day, and grant it just in time instead.',
       'Give each remaining admin a separate admin account with strong multi factor sign in.',
       'Add admin accounts to Protected Users and mark them as sensitive and not delegable.',
       'Alert on every change to these groups and review them every month.'])}
''', kw=['privileged accounts', 'Domain Admins', 'Enterprise Admins', 'just in time', 'Privileged Identity Management', 'PIM', 'Protected Users', 'account is sensitive and cannot be delegated', 'stale accounts', 'separate admin account', 'phishing resistant MFA'])

K.lesson('kerberos', 'Service accounts and Kerberos hygiene', f'''
<h3>The ticket with the seal of the other side</h3>
<p>At the cinema you buy a ticket at the counter, and somebody else tears it off at the door. The two do not have to talk to each other. The one at the door recognises the stamp.</p>
<p>Inside a company it works in a similar way, and it is called Kerberos. You ask the register for a ticket for the file server. You get one, and part of it is sealed with the secret of the file server. Only the server can open it.</p>
<p>Now comes the weak point. Everybody who is logged in may ask for such a ticket, for each service. That is intended. But whoever has a ticket at home can try out in peace with which secret it was sealed. If the secret is the name of the company and a year, then this takes a few minutes. And nobody notices anything, because it happens at their place and not at yours.</p>
{run('rc4_tickets')}
<h3>Four services</h3>
<p><code>svc_web</code> and <code>svc_backup</code> are all right. <code>svc_sql</code> uses the old seal, and its password is 2,190 days old. That is six years! <code>svc_print</code>, 900 days.</p>
<p>Why are they so old? Because nobody dares. The password is entered in some program, perhaps in three, and nobody remembers where. If one changes it, then something stops working on Monday morning.</p>
{versus('Service account choices', ['', 'Normal user account', 'gMSA'], [
    ['Password length', 'Whatever a person chose', 'Long and random'],
    ['Password changes', 'Often never', 'Automatically, every 30 days by default'],
    ['Who can use it', 'Anyone who knows the password', 'Only computers you name'],
    ['Offline guessing risk', 'High if the password is weak', 'Very low']],
    'Move every service you can to a gMSA.')}
<h3>An account without a human being</h3>
<p>The solution is called gMSA, and it is a pleasure. The register makes up the password itself, a very long one, and changes it by itself every 30 days. No human being knows it, nobody can write it on a slip of paper, nobody can take it along to their next job. Only the computers that are named may fetch it.</p>
{show('gMSAs and Protected Users with PowerShell', GMSA, {3: 'Needed once per domain before the first gMSA.', 5: 'Only computers in the Web Servers group can fetch this account’s password.', 8: 'Returns True when the server can use the account.', 10: 'Protected Users turns off NTLM, RC4 and delegation for this admin.'}, 'powershell')}
<p>After line 5 only the web servers may use this account. Line 8 is the test. If it says <code>True</code>, then the server can work with it, and you can forget the old password. Do not switch over all services in one weekend. One per week, beginning with the least important.</p>
''', kw=['Kerberos', 'service accounts', 'service tickets', 'gMSA', 'group Managed Service Account', 'KDS root key', 'AES', 'RC4', 'event 4769', '0x17', 'pre authentication', 'krbtgt', 'reset twice'])

K.lesson('hygiene', 'Directory health checks and safe protocols', f'''
<h3>The attic after twenty years</h3>
<p>A register has often been running since the year 2003. Two mergers, four heads of IT, one consultant who was there for three months. In an attic like this there is a great deal. An association with a company that no longer exists. A group that is called &ldquo;Temp2&rdquo; and is allowed to do everything.</p>
{table(['Tool', 'What it gives defenders', 'Cost'], [
    ['PingCastle', 'Health check report and risk score for a domain', 'Free basic edition'],
    ['Purple Knight', 'Security indicators for AD and Entra ID', 'Free'],
    ['BloodHound Community Edition', 'Graph of attack paths to admin rights', 'Free and open source'],
    ['Microsoft Defender for Identity', 'Alerts from domain controller activity', 'Part of Microsoft 365 E5 and similar plans'],
    ['Windows LAPS', 'Unique local admin password per computer', 'Built into Windows']])}
<h3>The map</h3>
<p>There are programs that go through the attic and write a list. The first two in the table give you a mark and an ordered list of what is to be done. This is a good beginning, since one sees after each repair how the mark gets better.</p>
<p>The third, BloodHound, draws a map. It shows every path from any ordinary account to the vault. The first time that somebody looks at it for their own company, it is usually quiet for a while. There are a few hundred paths. But then something nice happens. Many of them go through the same two or three places, like roads through a tunnel. If one closes the tunnel, then 300 paths have disappeared at once.</p>
<p>Others have this program too. So the question is not whether somebody will draw this map. It is who will do it first.</p>
{note('Run assessment tools only on directories you look after, with your organisation’s approval, and treat the reports as sensitive, because they are a map of your weak spots.', 'warn')}
''', kw=['PingCastle', 'Purple Knight', 'BloodHound', 'Defender for Identity', 'NTLM', 'LDAP signing', 'channel binding', 'SMB signing', 'LAPS', 'AD health check', 'attack path management'])

K.lesson('cloud', 'Entra ID: the cloud side of identity', f'''
<h3>The branch in the cloud</h3>
<p>Most companies today have the register twice. One in the cellar and one in the cloud, and a small program keeps the two in step. Whoever changes something in the one changes it in the other. So there are now two entrances to the same vault.</p>
{table(['Control', 'What it does'], [
    ['Conditional Access', 'Rules for when sign in is allowed and when MFA is required'],
    ['Block legacy authentication', 'Stops old protocols that cannot do MFA'],
    ['Phishing resistant MFA', 'Passkeys, FIDO2 keys or Windows Hello for Business for admins'],
    ['Privileged Identity Management', 'Admin roles granted just in time, with approval and expiry'],
    ['Emergency access accounts', 'Two cloud only accounts for when everything else fails, with alerts on any use'],
    ['Entra Connect server as Tier 0', 'Protected like a domain controller']])}
<h3>Rules that look at the situation</h3>
<p>In the cloud one can write rules that sound almost like sentences. &ldquo;If somebody logs in from a known device in the office, then the password and the fingerprint are enough. If it is an unknown device abroad, then please ask once more. If it is an administrator, then always with a key that one cannot photograph.&rdquo; This is called Conditional Access.</p>
<p>The second line is easily overlooked. There are old ways of fetching mail that were built before there was a second factor. They cannot ask for one at all. So they do not ask. You can have the strictest rules, and through this side door people come in with only a password. Switch it off, after looking for a few weeks at who is still using it.</p>
<h3>The hammer behind the glass</h3>
<p>The fifth line, two accounts for emergencies. What if you write a rule with a typing mistake, and from then on nobody can get in any more, not even you? It has happened. So there are two accounts to which none of the rules applies, with very long passwords, in an envelope in the safe. And if one of them is ever used, then a bell rings with everybody.</p>
''', kw=['Entra ID', 'Azure AD', 'Entra Connect', 'hybrid identity', 'Conditional Access', 'legacy authentication', 'passkeys', 'FIDO2', 'PIM', 'break glass accounts', 'emergency access'])

K.lesson('recover', 'Backups and recovery for identity', f'''
<h3>What if everything is gone</h3>
<p>Back to Ghana. What would have happened if the electricity had not failed there?</p>
<p>One can rebuild a server for photos. With the register it is different, because all of the others ask it. Who are you? Without an answer nobody can log in, not even the people who want to repair it. The documentation is in a folder for which one has to log in. The telephone numbers of the colleagues are in the address book, for which one has to log in.</p>
{steps('An identity recovery plan', ['Back up the system state of at least two domain controllers per domain, every day.',
       'Keep one copy offline or immutable, and test that it restores.',
       'Turn on the AD Recycle Bin.',
       'Document the forest recovery steps and who does what.',
       'Practise the recovery in an isolated lab and time it.'])}
<h3>One copy that is asleep</h3>
<p>The second step is the most important. Copies that are connected to the network are mirrored, or else they are destroyed along with the rest. One has to be asleep. On a tape in a cupboard, or with a provider that guarantees nobody can change it for 30 days, not even you.</p>
<p>And print something out. This sounds old-fashioned. The plan for the emergency, the telephone numbers, the passwords of the emergency accounts, in a folder, on paper. In a company in which everything is dead, a sheet of paper is the most modern device in the building.</p>
<h3>Practise with a stopwatch</h3>
<p>The fifth step is always left out, because it takes a day and there is always something more urgent. The first time it usually takes three days instead of four hours, since something is missing. One learns, for example, that the key for the encrypted backup was stored in the very register that one wants to restore. Better on a Thursday in March than on the day itself.</p>
''', kw=['backup', 'system state', 'offline backup', 'immutable backup', 'AD Recycle Bin', 'forest recovery', 'Maersk', 'disaster recovery'])

K.lesson('detect', 'Detecting attacks on identity', f'''
<h3>Six bells</h3>
{detect('Identity signals', [
    ['Member added to a privileged group (4728, 4732, 4756)', 'Domain controller security log, SIEM', 'Check the change ticket at once'],
    ['Many 4771 or 4625 failures across many accounts', 'Domain controllers', 'Look for password spraying, block the source'],
    ['Burst of 4769 requests with RC4 from one user', 'Domain controllers', 'Check the user and the service accounts involved'],
    ['Replication request from a non domain controller', 'Event 4662, Defender for Identity', 'Treat as a critical incident'],
    ['Tier 0 account signing in to a lower tier (4624)', 'Workstation and server logs', 'Block with policy, reset the password'],
    ['Sign in to a honey account', 'Domain controllers', 'High confidence alert']])}
<p>Go through them once with the town hall in mind. Somebody has been entered as mayor. Somebody is trying one date of birth after the other at every counter. Somebody is fetching tickets for every office in the building within one minute, without wanting to go to any of them. Somebody who does not work there is asking for a complete copy of the register. The head of the vault is at a counter in the hall. And somebody is asking for a citizen who does not exist and whom you have made up as a trap.</p>
<p>The fourth is the worst. The computers that keep the register send each other copies, this is normal. If another computer asks for one, for example a laptop in accounts, then somebody is pretending to be one of them. After that they have everything. For this alert one gets out of bed.</p>
<h3>One password on 400 accounts</h3>
<p>With the second line there is a trick that one has to know. Normally somebody tries many passwords on one account, and after five it is locked. So somebody can do it the other way round. One password, <code>Winter2026!</code>, on 400 accounts. Each account sees only one error. Nothing is locked. One only notices if one counts across all the accounts.</p>
{attck([
    ['Steal or forge Kerberos tickets: Kerberoasting (T1558.003)', 'Prevent: gMSAs, AES only. Detect: 4769 bursts and RC4.'],
    ['AS-REP roasting (T1558.004)', 'Prevent: keep pre authentication required for every account.'],
    ['OS credential dumping: DCSync (T1003.006)', 'Prevent: limit replication rights. Detect: 4662, Defender for Identity.'],
    ['Golden ticket (T1558.001)', 'Prevent: protect Tier 0. Respond: reset krbtgt twice.'],
    ['Valid accounts: domain accounts (T1078.002)', 'Prevent: MFA, stale account cleanup. Detect: unusual sign ins.'],
    ['Account manipulation (T1098)', 'Detect: privileged group change alerts.']])}
''', kw=['detection', 'event 4728', 'event 4732', 'event 4756', 'event 4771', 'event 4740', 'event 4769', 'event 4662', 'password spraying', 'DCSync', 'Kerberoasting', 'golden ticket', 'T1558.003', 'T1558.004', 'T1003.006', 'T1558.001', 'T1078.002', 'T1098'])

K.lesson('setup', 'Setting it up: a practice domain', f'''
<h3>A small town in three virtual machines</h3>
<p>One needs a register server, a second server and one Windows computer. All three as free test versions. This takes a good half-day, and it is worth more than ten videos.</p>
{setup('Build a small practice domain in virtual machines', [
    ['Machines', 'Download the free Windows Server evaluation from the Microsoft Evaluation Center and create two virtual machines: one domain controller and one member server. Add a Windows 11 evaluation client.'],
    ['Create the domain', 'On the server: <code>Install-WindowsFeature AD-Domain-Services -IncludeManagementTools</code> then <code>Install-ADDSForest -DomainName lab.example</code>.'],
    ['Tiers', 'Create organisational units for Tier 0, Tier 1 and Tier 2, with separate admin accounts and groups for each.'],
    ['Block sign in to lower tiers', 'With Group Policy, use the user rights “Deny log on locally” and “Deny log on through Remote Desktop Services” so Tier 0 groups cannot sign in to Tier 1 and Tier 2 computers.'],
    ['gMSA and Protected Users', 'Run the PowerShell from this chapter, then check with <code>Get-ADServiceAccount svc_web</code>.'],
    ['Windows LAPS', 'Run <code>Update-LapsADSchema</code>, set the LAPS Group Policy, and read a password with <code>Get-LapsADPassword</code>.'],
    ['Health check', 'Run PingCastle or Purple Knight against your lab domain and fix the top findings.']])}
{lab('Inside your lab domain only: add a test account to Domain Admins and find event 4728 on the domain controller. Then try to sign in to the Windows 11 client with a Tier 0 account and confirm the deny policy refuses it.')}
<h3>The best moment</h3>
<p>The best moment in the exercise comes with the fourth step. You log in to the laptop with your most powerful account, the one that is allowed to do everything, and Windows says, &ldquo;This is not permitted.&rdquo; For a second one is annoyed. And then one understands that precisely this is the point.</p>
''', kw=['setup', 'Windows Server evaluation', 'Install-ADDSForest', 'organisational units', 'Deny log on locally', 'Group Policy', 'Get-ADServiceAccount', 'Update-LapsADSchema', 'PingCastle', 'lab'])

K.lesson('teams', 'Red, Blue and Purple on identity', f'''
<h3>One path per week</h3>
{teams('With written permission, maps attack paths in the directory, checks for weak service accounts, stale accounts and tier breaks, and shows how far one ordinary account could reach.',
       'Builds the tier model and privileged access workstations, empties standing admin groups, moves services to gMSAs, enforces AES and MFA, runs health checks, keeps offline backups and alerts on privileged changes.',
       'Agrees safe tests such as adding a test account to a watched group or signing in to a honey account, measures how fast the SOC responds, and re-runs BloodHound after each fix to confirm paths are gone.')}
<p>A good way of working that is not very spectacular. Red draws the map on Monday and picks out the shortest path to the vault. On Wednesday they sit down together, and Blue asks for each step, &ldquo;Can we cut it here, without anybody not being able to work any more?&rdquo; On Friday it has been cut. The following Monday Red draws the map anew.</p>
<p>After a quarter of a year these are twelve paths, and with them, because of the tunnels, perhaps a thousand. Nobody had to work at night. And there is a curve that goes downwards, which one can show to the management without having to explain a single technical word.</p>
''', kw=['red team', 'blue team', 'purple team', 'attack path'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Separate admin accounts, MFA, no admin sign in on ordinary laptops.</p>',
    '<p>Tier model, Protected Users, gMSAs, LAPS, AES only Kerberos, privileged group alerts.</p>',
    '<p>Privileged access workstations, PingCastle and BloodHound reviews, Defender for Identity, tested forest recovery.</p>',
    '<p>Enterprise access model across Entra ID and AD, just in time everything, phishing resistant sign in for all admins.</p>')}
{grow('Explain why identity is the main target.', 'Harden and watch a lab directory.', 'Run identity defence for a whole company.')}
<h3>How many people have the master key</h3>
<p>A company with 2,000 people. In the group of the domain administrators there are 34 accounts. Everybody is astonished, nobody knows why there are so many. Suppose that the chance of an account being stolen in one year is one percent for each.</p>
{f"With 34 accounts: {(1-0.99**34)*100:.0f} percent a year that at least one is stolen. With 3 accounts: {(1-0.99**3)*100:.0f} percent"}
<p>From 29 to 3 percent, only by crossing out names. And with rights that only exist for two hours it becomes even less, since most of the time there is nothing there that one could steal. No product that one can buy has such an effect. It only takes 31 conversations, and some of them are not easy. &ldquo;But I have always had it.&rdquo;</p>
<h3>A second example: the keys of a theatre in Tirana</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In one of the theatres in Tirana there are 412 doors. Stage, workshops, dressing rooms, the store with the costumes, the control room for the lighting, the roof. The house manager is called Drita Hoxha, and in her office hangs a board with hooks. Her predecessor had given her a sheet of paper with it. &ldquo;Who has a key.&rdquo; On it were 60 names. 19 of them no longer worked there. One had died.</p>
<p>There was one key that opened everything. Eleven people had it. The director, the technical manager, two caretakers, the conductor, who had never used it, and some whose reasons nobody could remember.</p>
<p>&ldquo;I began with a question,&rdquo; says Drita. &ldquo;Not, who may have it. I asked each of them, when did you last need it?&rdquo; The conductor laughed and laid it on the table. In the end there were three, and these three no longer carry it with them. It lies in a box with a glass pane, and whoever takes it out writes down the time.</p>
<p>One evening a stagehand&rsquo;s dressing room door was jammed. One of the caretakers wanted to be kind, went and got the big key and opened it. Then he was called away, and the key stayed in the door, in the corridor through which 80 extras were just walking. It hung there for 20 minutes. Nothing happened. Since then the following applies. The big key never goes onto the floor with the dressing rooms. For the dressing rooms there is a different one that only opens dressing rooms. &ldquo;It is not about whom I trust,&rdquo; says Drita. &ldquo;It is about where the key is hanging while I am being called away.&rdquo;</p>
<p>The supplier of the stage machinery comes twice a year. He gets a key for two days, with a yellow ribbon. On the third day somebody rings him up.</p>
<p>And the board itself, with all the hooks and the list? One summer there was a pipe burst in her office. The list was a grey lump. For a week nobody knew which key belonged to which door, 412 of them, and in the evening there was Verdi. Since then a copy has been lying with her sister in Durrës, on paper, in a drawer. Every New Year they compare the two. &ldquo;She thinks I am mad,&rdquo; says Drita. &ldquo;But she has a very dry drawer.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Our administrators are experienced, they know what they are doing.&rdquo; They certainly do. Asha made no mistake when she was helping at laptop 114. She was kind and quick. The mistake is an arrangement in which kindness leaves the most powerful key of the company lying on a laptop. So do not rely on everybody thinking of it at every moment. Build it in such a way that it cannot happen.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Think of a place with many doors, a school, a hospital, a sports club. Who has the key that opens everything? How many people? Do they carry it on them? What happens if one of them leaves?</p>
<p>Then ask the same about something that you administer yourself. Perhaps you are the one for the family&rsquo;s shared photos, or for the club&rsquo;s website. If you were ill tomorrow, who could get in? And who can still get in, although they have long since left? Both questions belong together, and for both of them a sheet of paper in a dry drawer is a good answer.</p>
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
