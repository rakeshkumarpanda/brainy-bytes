# Identity 1.2: Linux hardening. Checked against the CIS Benchmarks overview (Level 1 and Level 2 profiles), the
# OpenSSH sshd_config manual (PermitRootLogin, PasswordAuthentication, KbdInteractiveAuthentication, MaxAuthTries,
# AllowGroups, sshd -t and sshd -T), the Ubuntu documentation for ufw and unattended-upgrades, the Fedora and RHEL
# documentation for dnf-automatic and SELinux, the AppArmor documentation (aa-status), the Linux audit project
# (auditctl, augenrules, ausearch), the Lynis project (hardening index), the fail2ban defaults (bantime 10m, findtime
# 10m, maxretry 5), systemd.exec and systemd-analyze security, AIDE, the CVE-2024-3094 xz utils advisory (versions
# 5.6.0 and 5.6.1, found in March 2024 by Andres Freund after noticing slow SSH logins) and the Qualys regreSSHion
# advisory CVE-2024-6387 (July 2024, fixed in OpenSSH 9.8p1, LoginGraceTime 0 as a stop gap), and the MITRE
# ATT&CK entries T1110, T1098.004, T1053.003, T1543.002 and T1548.001.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-linux')
K = Kit()

K.code('sshd_audit', r'''
# Check an SSH server config against a hardened baseline (made up sshd_config text)
config = """
Port 22
PermitRootLogin yes
PasswordAuthentication yes
MaxAuthTries 6
X11Forwarding yes
"""
WANT = {"permitrootlogin": "no", "passwordauthentication": "no", "kbdinteractiveauthentication": "no",
        "maxauthtries": "3", "x11forwarding": "no"}

have = {}
for line in config.strip().splitlines():
    key, value = line.split(None, 1)
    have[key.lower()] = value.strip()

for key, good in WANT.items():
    now = have.get(key, "(default)")
    print(f"{'OK ' if now == good else 'FIX'} {key:30} now: {now:10} want: {good}")
print("After editing, test with: sudo sshd -t   then see the real settings with: sudo sshd -T")
''')

K.code('perms', r'''
# Find risky file permissions in a list of files (made up paths and modes), like a hardening scanner does
import stat

files = [("/usr/bin/passwd", 0o104755), ("/usr/local/bin/backup.sh", 0o100777),
         ("/etc/shadow", 0o100640), ("/opt/app/tool", 0o104755), ("/etc/ssh/sshd_config", 0o100600)]
EXPECTED_SUID = {"/usr/bin/passwd", "/usr/bin/sudo", "/usr/bin/su"}

for path, mode in files:
    notes = []
    if mode & stat.S_IWOTH:
        notes.append("anyone can change it")
    if mode & stat.S_ISUID and path not in EXPECTED_SUID:
        notes.append("unexpected SUID, runs with the owner's rights")
    print(f"{stat.filemode(mode)} {path:28} {'; '.join(notes) if notes else 'fine'}")
''')

K.code('sysctl_check', r'''
# Compare kernel network and memory settings with a hardened baseline (made up current values)
current = {"net.ipv4.ip_forward": 1, "net.ipv4.tcp_syncookies": 1, "kernel.randomize_va_space": 2,
           "net.ipv4.conf.all.accept_redirects": 1, "net.ipv4.conf.all.rp_filter": 0, "fs.suid_dumpable": 2}
baseline = {"net.ipv4.ip_forward": (0, "not a router, so do not forward packets"),
            "net.ipv4.tcp_syncookies": (1, "survive floods of half open connections"),
            "kernel.randomize_va_space": (2, "full address randomisation"),
            "net.ipv4.conf.all.accept_redirects": (0, "ignore ICMP redirects that change routes"),
            "net.ipv4.conf.all.rp_filter": (1, "drop packets with spoofed source addresses"),
            "fs.suid_dumpable": (0, "no memory dumps from privileged programs")}
bad = 0
for key, (want, why) in baseline.items():
    if current[key] != want:
        bad += 1
        print(f"set {key} = {want}   ({why})")
print(f"{bad} of {len(baseline)} settings to change. Put them in /etc/sysctl.d/99-hardening.conf and run sysctl --system")
''')

K.code('authlog', r'''
# Spot repeated failed SSH sign ins and decide who to block, the way fail2ban does (made up log, documentation IPs)
import re
from collections import Counter

log = """Dec  2 09:00:01 web1 sshd[811]: Failed password for root from 203.0.113.7 port 50122 ssh2
Dec  2 09:00:03 web1 sshd[811]: Failed password for root from 203.0.113.7 port 50124 ssh2
Dec  2 09:00:05 web1 sshd[812]: Failed password for invalid user admin from 203.0.113.7 port 50130 ssh2
Dec  2 09:00:06 web1 sshd[813]: Failed password for asha from 198.51.100.20 port 61000 ssh2
Dec  2 09:00:07 web1 sshd[814]: Failed password for invalid user test from 203.0.113.7 port 50133 ssh2
Dec  2 09:00:09 web1 sshd[815]: Failed password for invalid user oracle from 203.0.113.7 port 50140 ssh2
Dec  2 09:00:30 web1 sshd[816]: Accepted publickey for asha from 198.51.100.20 port 61002 ssh2"""
MAXRETRY = 5                                     # fail2ban's default
fails = Counter(re.findall(r"Failed password for .*? from (\S+)", log))
for ip, n in fails.items():
    print(f"{ip:15} {n} failed -> {'BLOCK for 10 minutes' if n >= MAXRETRY else 'watch'}")
print("Better still: turn off password sign in, then these guesses cannot succeed at all.")
''')

K.code('patch_sla', r'''
# Which security updates are overdue under an example policy? (made up packages and ages)
SLA = {"critical": 7, "high": 14, "medium": 30}   # days allowed, an example policy
pending = [("openssh-server", "critical", 9), ("libxml2", "high", 5), ("curl", "medium", 41), ("vim", "medium", 3)]
for pkg, sev, age in pending:
    late = age - SLA[sev]
    print(f"{pkg:15} {sev:8} {age:3} days old  {'OVERDUE by ' + str(late) + ' days' if late > 0 else 'within policy'}")
''')

SSHD = '''# /etc/ssh/sshd_config.d/50-hardening.conf
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
AllowGroups sshusers
X11Forwarding no
LoginGraceTime 30'''

AUDIT = '''# /etc/audit/rules.d/50-watch.rules   (load with: sudo augenrules --load)
-w /etc/passwd -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/sudoers -p wa -k sudoers
-w /etc/sudoers.d/ -p wa -k sudoers
-w /etc/ssh/sshd_config -p wa -k sshd
-w /root/.ssh/ -p wa -k rootkeys'''

UNIT = '''# sudo systemctl edit myapp.service   (adds a drop-in with these lines)
[Service]
User=myapp
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/myapp
CapabilityBoundingSet='''

UFW = '''sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why a new server needs hardening on day one', f'''
{talk('Most of the internet runs on Linux: web servers, cloud machines, containers, routers and many smart devices. A fresh server is built to be easy to use, not to be safe on the open internet, and automated scanners start knocking on every new public address within minutes. Hardening means switching off what you do not need, tightening what you keep, keeping it patched, and recording what happens. Three real stories show why. In 2016 the Mirai botnet took over hundreds of thousands of Linux based cameras and routers simply by trying their default passwords, then used them to knock big websites offline. In March 2024 an engineer, Andres Freund, noticed that SSH logins on his test machine took about half a second longer than usual, and traced it to a backdoor hidden in the xz compression library, versions 5.6.0 and 5.6.1 (CVE-2024-3094). Because he looked closely, most stable systems were never affected. In July 2024 Qualys reported regreSSHion (CVE-2024-6387), a flaw in the OpenSSH server fixed in version 9.8p1. Teams with fast patching closed it within days.')}
{risk('An unhardened Linux server can be taken over through weak SSH settings, default or reused passwords, unpatched software or services that should not be running, and without logging nobody notices. A single server is often the step into the rest of the network.')}
{wwh('Linux hardening means reducing what is exposed, tightening sign in and permissions, patching quickly and logging changes.',
     'Linux runs most servers and devices, and scanners find weak ones automatically within minutes of going online.',
     'Follow a baseline such as the CIS Benchmark: secure SSH, a default deny firewall, automatic security updates, AppArmor or SELinux, least privilege, audit logging, then check with Lynis or OpenSCAP.')}
{viz('ehlinux')}
''', kw=['Linux hardening', 'server hardening', 'Mirai', 'default passwords', 'xz utils backdoor', 'CVE-2024-3094', 'Andres Freund', 'regreSSHion', 'CVE-2024-6387', 'OpenSSH 9.8p1', 'attack surface'])

K.lesson('baseline', 'Start from a baseline: CIS Benchmarks and friends', f'''
{talk('You do not have to invent hardening rules yourself. The Center for Internet Security publishes free CIS Benchmarks for Ubuntu, Debian, Red Hat and other systems, written by volunteers from many companies. Each benchmark has a Level 1 profile, which is safe for almost every server and rarely breaks anything, and a Level 2 profile, which is stricter and suits systems holding sensitive data. Governments publish similar guides, such as the DISA STIGs used by the US Department of Defense. Tools can apply and check these baselines for you: OpenSCAP and Ubuntu Security Guide can scan against a profile, Ansible roles can apply it, and Lynis gives a quick hardening index from 0 to 100 with tips. A baseline gives the whole team one agreed standard, which makes reviews and audits far simpler.')}
{table(['Resource', 'What it gives you', 'Good for'], [
    ['CIS Benchmark Level 1', 'Practical settings that rarely break things', 'Every server'],
    ['CIS Benchmark Level 2', 'Stricter settings, more care needed', 'Sensitive data, regulated systems'],
    ['DISA STIG', 'US government configuration guides', 'Government and defence work'],
    ['OpenSCAP or Ubuntu Security Guide', 'Automatic scan and report against a profile', 'Proving compliance'],
    ['Lynis', 'Quick audit with a hardening index and tips', 'Fast checks on any Linux system'],
    ['Ansible or another configuration tool', 'Applies the same settings everywhere', 'Keeping many servers identical']])}
{note('Test a baseline on a copy first. A Level 2 rule can block something your application needs, and it is better to learn that in the lab than in production.', 'tip')}
''', kw=['CIS Benchmarks', 'Level 1', 'Level 2', 'DISA STIG', 'OpenSCAP', 'Ubuntu Security Guide', 'usg', 'Lynis', 'hardening index', 'Ansible', 'baseline'])

K.lesson('ssh', 'Locking down SSH', f'''
{talk('SSH is the front door of most Linux servers, so it gets the most attention from scanners. The safest set up uses SSH keys only, so there is no password to guess, and never lets anyone sign in directly as root. People sign in with their own named account and use sudo when they need admin rights, which also leaves a record of who did what. Limit who may use SSH at all with AllowGroups, lower MaxAuthTries, and switch off features you do not use, such as X11 forwarding. Put your settings in a small file under /etc/ssh/sshd_config.d/ so updates do not overwrite them, test the file with sshd -t before reloading, and keep a second session open while you change things so a mistake cannot lock you out. For extra protection, allow SSH only from a VPN or a bastion host, and protect keys with passphrases or hardware security keys.')}
{run('sshd_audit')}
{show('A hardened SSH drop in file', SSHD, {2: 'No direct root sign in. Use your own account, then sudo.', 3: 'Keys only, so there is nothing to guess.', 7: 'Only members of this group may use SSH.', 9: 'Unauthenticated connections are dropped after 30 seconds.'}, 'text')}
{versus('SSH sign in methods', ['', 'Password', 'SSH key', 'Hardware security key'], [
    ['Can be guessed from the internet', 'Yes', 'No', 'No'],
    ['Stolen file is enough on its own', 'Not a file', 'Yes, unless it has a passphrase', 'No, the device must be touched'],
    ['Set up effort', 'None', 'Low', 'Medium'],
    ['Recommended', 'No', 'Yes', 'Best for admins']],
    'Turn password sign in off once every user has a key.')}
''', kw=['SSH hardening', 'sshd_config', 'sshd_config.d', 'PermitRootLogin', 'PasswordAuthentication', 'KbdInteractiveAuthentication', 'MaxAuthTries', 'AllowGroups', 'X11Forwarding', 'LoginGraceTime', 'sshd -t', 'sshd -T', 'SSH keys', 'FIDO2 security key', 'bastion host'])

K.lesson('surface', 'Fewer doors: services, ports and the firewall', f'''
{talk('Every running service is a possible way in, so the next step is to remove what you do not need. List what is listening on the network with <code>ss -tulpn</code> and what is running with <code>systemctl list-units --type=service --state=running</code>. Stop and disable anything the server does not need, and uninstall it if you can. Then add a host firewall with a default deny rule for incoming traffic, and allow only the ports the server really serves, such as 22 for SSH and 443 for HTTPS. On Ubuntu the simple tool is ufw, on Red Hat and Fedora it is firewalld, and both sit on top of the kernel’s nftables. Cloud security groups add another layer in front of the server, which matches the segmentation ideas from the network section.')}
{show('A default deny firewall with ufw', UFW, {1: 'Block every incoming connection unless a rule allows it.', 3: 'Allow SSH before enabling, so you do not lock yourself out.', 4: 'Allow HTTPS for the web server.'}, 'bash')}
{steps('Shrinking the attack surface', ['List listening ports with <code>ss -tulpn</code> and running services with systemctl.',
       'Disable and remove services the server does not need.',
       'Make databases and admin panels listen only on 127.0.0.1 or a private network.',
       'Set a default deny inbound firewall and allow only the needed ports.',
       'Check from outside, for example from another lab machine, that only those ports answer.'])}
''', kw=['attack surface', 'ss -tulpn', 'systemctl', 'disable services', 'ufw', 'firewalld', 'nftables', 'default deny', 'security groups', 'listening ports'])

K.lesson('patch', 'Patching quickly and safely', f'''
{talk('Most successful break ins use a flaw that already had a fix. Turn on automatic security updates: on Ubuntu and Debian the unattended-upgrades package does this, and on Fedora and Red Hat dnf-automatic does the same job. Some updates, such as a new kernel, need a reboot, so plan a regular reboot window or use live patching where your distribution offers it. Keep a list of what is installed, set a policy for how fast each severity must be fixed, and watch your distribution’s security announcements. The xz story also teaches a quieter lesson: production servers should run the stable release of a distribution, not testing or rolling versions, because new code needs time to be checked by many eyes.')}
{run('patch_sla')}
{table(['Distribution family', 'Automatic security updates', 'Check what is pending'], [
    ['Ubuntu, Debian', '<code>sudo apt install unattended-upgrades</code> then <code>sudo dpkg-reconfigure -plow unattended-upgrades</code>', '<code>apt list --upgradable</code>'],
    ['Fedora, RHEL, Rocky, Alma', '<code>sudo dnf install dnf-automatic</code>, set <code>apply_updates = yes</code> in <code>/etc/dnf/automatic.conf</code>, enable its timer', '<code>dnf check-update --security</code>'],
    ['Any', 'Reboot after kernel updates, or use live patching', '<code>needs-restarting -r</code> on RHEL family, <code>/var/run/reboot-required</code> on Ubuntu']])}
''', kw=['patching', 'unattended-upgrades', 'dnf-automatic', 'security updates', 'kernel updates', 'live patching', 'reboot', 'patch SLA', 'stable release'])

K.lesson('privilege', 'Least privilege: users, sudo and file permissions', f'''
{talk('Give every person their own account, never share root, and give sudo only to the people and commands that need it. Edit sudo rules only with visudo, which checks the file before saving. Run each application as its own unprivileged user, never as root. Check file permissions: sensitive files such as /etc/shadow must not be readable by everyone, scripts that run as root must not be writable by others, and programs with the SUID bit, which run with the owner’s rights, should be a short known list. Find them with <code>find / -xdev -perm -4000 -type f</code>. Lock accounts after repeated failed passwords with pam_faillock, and remove accounts of people who leave on the same day.')}
{run('perms')}
{table(['Check', 'How', 'Why'], [
    ['Who has sudo', '<code>getent group sudo wheel</code> and files in <code>/etc/sudoers.d/</code>', 'Admin rights only for those who need them'],
    ['Unexpected SUID programs', '<code>find / -xdev -perm -4000 -type f</code>', 'They run with root rights if owned by root'],
    ['World writable files', '<code>find / -xdev -type f -perm -0002</code>', 'Anyone could change them'],
    ['Accounts with empty passwords', '<code>sudo awk -F: \'($2 == "") {print $1}\' /etc/shadow</code>', 'Should be none'],
    ['Users with UID 0', '<code>awk -F: \'($3 == 0) {print $1}\' /etc/passwd</code>', 'Only root should have UID 0']])}
''', kw=['least privilege', 'sudo', 'visudo', 'sudoers', 'SUID', 'SGID', 'file permissions', 'world writable', 'pam_faillock', 'service accounts', 'UID 0', '/etc/shadow'])

K.lesson('mac', 'Mandatory access control and service sandboxing', f'''
{talk('Normal Linux permissions let a program do anything its user may do. Mandatory access control adds a second set of rules that limit what each program may touch, even if it is broken into. Ubuntu and Debian use AppArmor, with a profile per program, and Red Hat and Fedora use SELinux, which labels every file and process. Leave them on and in enforcing mode. A common bad habit is to run <code>setenforce 0</code> when something does not work. Instead, read the denial message in the logs and fix the rule. systemd can also sandbox each service with a few lines, such as NoNewPrivileges, ProtectSystem and PrivateTmp, and <code>systemd-analyze security</code> gives each service an exposure score from 0, very locked down, to 10, fully exposed.')}
{show('Sandboxing a service with systemd', UNIT, {3: 'Run as its own user, never root.', 4: 'The program cannot gain more rights later, for example through SUID files.', 5: 'The whole system is read only for this service.', 8: 'Only this folder may be written.', 9: 'Empty, so the service gets no special kernel capabilities.'}, 'text')}
{table(['Tool', 'Distributions', 'Check status', 'When something is blocked'], [
    ['AppArmor', 'Ubuntu, Debian, SUSE', '<code>sudo aa-status</code>', 'Read the DENIED line in the logs, then adjust the profile'],
    ['SELinux', 'RHEL, Fedora, Rocky, Alma', '<code>getenforce</code> or <code>sestatus</code>', 'Read the AVC denial with <code>ausearch -m avc</code>, then fix labels or booleans'],
    ['systemd sandboxing', 'Any modern distribution', '<code>systemd-analyze security</code>', 'Relax one option at a time and retest']])}
''', kw=['mandatory access control', 'MAC', 'AppArmor', 'aa-status', 'SELinux', 'enforcing', 'setenforce', 'AVC denial', 'systemd sandboxing', 'NoNewPrivileges', 'ProtectSystem', 'PrivateTmp', 'systemd-analyze security', 'exposure score'])

K.lesson('kernel', 'Kernel settings and file integrity', f'''
{talk('The kernel has settings, called sysctl values, that change how it handles the network and memory. A small set of them makes a server harder to misuse: turn off packet forwarding unless it is a router, ignore ICMP redirects, drop packets with spoofed addresses, keep SYN cookies and full address randomisation on, and stop privileged programs from writing memory dumps. Save them in a file under /etc/sysctl.d/ so they survive a reboot. File integrity monitoring is the last piece. A tool such as AIDE takes a fingerprint of important files, and a daily check reports anything that changed, so an unexpected change to a system program or config file stands out.')}
{run('sysctl_check')}
{setup('AIDE file integrity in a lab', [
    ['Install', '<code>sudo apt install aide</code> or <code>sudo dnf install aide</code>'],
    ['Create the first fingerprint database', '<code>sudo aideinit</code> on Debian and Ubuntu, or <code>sudo aide --init</code> then move the new database into place as the documentation says'],
    ['Check later', '<code>sudo aide --check</code>, usually from a daily timer, and send the report to the team'],
    ['After planned changes', 'Update the database so only unexpected changes are reported']])}
''', kw=['sysctl', 'kernel hardening', 'ip_forward', 'accept_redirects', 'rp_filter', 'tcp_syncookies', 'randomize_va_space', 'ASLR', 'suid_dumpable', 'file integrity monitoring', 'AIDE', 'sysctl.d'])

K.lesson('logging', 'Logging and detection on Linux', f'''
{talk('Hardening reduces what can go wrong, and logging shows you when something still does. systemd’s journal and the auth log record sign ins, sudo use and service events. The Linux audit system, auditd, can watch key files and record every change to them with a tag you can search later. Send logs to a central place, such as a SIEM, so an intruder cannot quietly delete them on the server itself. fail2ban reads the logs and blocks addresses that fail too often, with defaults of 5 failures within 10 minutes leading to a 10 minute ban. It is a useful extra, but turning off password sign in removes the risk at its root.')}
{run('authlog')}
{show('auditd rules that watch key files', AUDIT, {2: 'Write or attribute changes to /etc/passwd are recorded with the tag identity.', 4: 'Any change to who may use sudo.', 7: 'New SSH keys for root are a classic way to keep access.'}, 'text')}
{detect('Linux signals', [
    ['Many failed SSH sign ins from one address', 'auth log or journal, fail2ban', 'Confirm password sign in is off, block if needed'],
    ['New key added to an authorized_keys file', 'auditd watch, file integrity check', 'Confirm the change was planned, remove if not'],
    ['Changes to sudoers or /etc/passwd', 'auditd tags sudoers and identity', 'Check against a change ticket'],
    ['New cron job or systemd service', 'auditd, AIDE, EDR', 'Check who created it and why'],
    ['SELinux or AppArmor switched off', 'Audit log, configuration checks', 'Treat as a serious alert and turn it back on'],
    ['Unexpected outbound connections from a server', 'Firewall logs, network detection', 'Investigate the process making them']])}
{attck([
    ['Brute force on SSH (T1110)', 'Prevent: keys only, MaxAuthTries, firewall. Detect: failed sign in counts.'],
    ['Account manipulation: SSH authorized keys (T1098.004)', 'Detect: auditd watch on .ssh folders, AIDE.'],
    ['Scheduled task: cron (T1053.003)', 'Detect: auditd on cron folders, file integrity.'],
    ['Create or modify system process: systemd service (T1543.002)', 'Detect: new unit files, EDR.'],
    ['Abuse elevation control: setuid and setgid (T1548.001)', 'Prevent: short SUID list, nosuid mounts. Detect: new SUID files.']])}
''', kw=['logging', 'journald', 'auth.log', 'auditd', 'auditctl', 'augenrules', 'ausearch', 'fail2ban', 'SIEM', 'authorized_keys', 'cron', 'T1110', 'T1098.004', 'T1053.003', 'T1543.002', 'T1548.001'])

K.lesson('setup', 'Setting it up: a hardened practice server', f'''
{setup('Harden a practice Ubuntu server in a virtual machine', [
    ['Create the lab', 'Install VirtualBox or use any cloud free tier, and create an Ubuntu Server LTS machine you own. Take a snapshot first so you can roll back.'],
    ['First audit', '<code>sudo apt install lynis</code> then <code>sudo lynis audit system</code>. Write down the hardening index.'],
    ['Users and keys', 'Create your own user, add it to the sudo group, copy your public key with <code>ssh-copy-id</code>, and test that key sign in works.'],
    ['SSH', 'Create the drop in file from this chapter, run <code>sudo sshd -t</code>, then <code>sudo systemctl reload ssh</code> while keeping your current session open.'],
    ['Firewall', 'Run the ufw commands from this chapter and check with <code>sudo ufw status verbose</code>.'],
    ['Updates', '<code>sudo dpkg-reconfigure -plow unattended-upgrades</code> and choose Yes.'],
    ['AppArmor and audit', 'Check <code>sudo aa-status</code>, then <code>sudo apt install auditd</code> and add the rules file from this chapter.'],
    ['Second audit', 'Run Lynis again and compare the hardening index with your first one.']])}
{lab('In your own virtual machine only, try to sign in with a password after turning password sign in off, and confirm it is refused. Then look for the matching line with <code>sudo journalctl -u ssh</code>. Edit /etc/passwd with a harmless comment change, then run <code>sudo ausearch -k identity</code> and find your own change in the audit log.')}
''', kw=['setup', 'VirtualBox', 'Ubuntu Server LTS', 'Lynis', 'ssh-copy-id', 'snapshot', 'ufw', 'unattended-upgrades', 'auditd', 'journalctl', 'ausearch'])

K.lesson('teams', 'Red, Blue and Purple on Linux servers', f'''
{teams('With written permission and an agreed scope, checks the organisation’s servers against the baseline, looks for weak SSH settings, missing patches and risky permissions, and reports what an outsider could reach.',
       'Applies the CIS baseline with a configuration tool, keeps SSH key only, runs firewalls, automatic updates, AppArmor or SELinux, auditd and central logging, and fixes findings within the patch policy.',
       'Agrees harmless tests, such as adding a test key to a lab server’s authorized_keys or creating a test cron entry, and checks that the alert reaches the SOC with the right details.')}
''', kw=['red team', 'blue team', 'purple team', 'configuration management'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows to patch and to use SSH keys. A student hardens a single server with a baseline and checks it with Lynis. A professional keeps hundreds of servers on the same baseline with automation and watches them centrally. An expert designs images that are hardened before they ever start, with sandboxed services, signed packages and no manual changes at all.')}
{ladder(
    '<p>Updates on, SSH keys, no root sign in, firewall on.</p>',
    '<p>CIS Level 1, least privilege, sudo rules, AppArmor or SELinux enforcing, Lynis checks.</p>',
    '<p>Ansible or similar for every server, auditd and central logs, AIDE, patch SLAs, OpenSCAP reports.</p>',
    '<p>Hardened golden images, immutable servers, systemd sandboxing everywhere, supply chain checks on packages.</p>')}
{grow('Explain why a fresh server needs hardening.', 'Harden and audit a server yourself.', 'Keep a whole fleet hardened and watched.')}
''', kw=['beginner', 'expert', 'golden image', 'immutable infrastructure'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: scanners find new servers in minutes. Mirai 2016, xz utils backdoor 2024 (CVE-2024-3094), regreSSHion 2024 (CVE-2024-6387).',
    '<b>Baseline</b>: CIS Level 1 for every server, Level 2 for sensitive ones. Check with Lynis or OpenSCAP.',
    '<b>SSH</b>: keys only, no root sign in, AllowGroups, MaxAuthTries 3, test with sshd -t.',
    '<b>Surface</b>: remove unused services, default deny firewall, databases on localhost only.',
    '<b>Patching</b>: unattended-upgrades or dnf-automatic, reboot window, stable releases.',
    '<b>Privilege and sandboxing</b>: own accounts, careful sudo, short SUID list, AppArmor or SELinux enforcing, systemd sandboxing.',
    '<b>Watch</b>: sysctl baseline, AIDE, auditd rules, central logs, fail2ban as an extra.'],
    'Identity 1.3: Windows hardening.')}
{files('Two tasks: an SSH config checker and a failed sign in counter.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why should a new internet facing server be hardened at once?', ['It looks nicer', 'Automated scanners start probing new addresses within minutes', 'It makes it faster', 'It is required by Linux'], 1, 'Scanners.', 'Weak servers are found automatically.')
K.quiz('e', 'Which SSH setting stops password guessing completely?', ['Port 2222', 'PasswordAuthentication no', 'X11Forwarding no', 'Banner'], 1, 'No passwords.', 'With keys only there is nothing to guess.')
K.quiz('e', 'How should admins get root rights?', ['Sign in as root', 'Sign in with their own account and use sudo', 'Share one root password', 'Use a guest account'], 1, 'Own account.', 'sudo also records who did what.')
K.quiz('e', 'What does a default deny inbound firewall do?', ['Blocks all outgoing traffic', 'Blocks incoming connections unless a rule allows them', 'Allows everything', 'Encrypts traffic'], 1, 'Deny unless allowed.', 'Only the ports you choose answer.')
K.quiz('m', 'What is the difference between CIS Level 1 and Level 2?', ['None', 'Level 1 is practical for almost every server, Level 2 is stricter for sensitive systems', 'Level 2 is for desktops', 'Level 1 is paid'], 1, 'Strictness.', 'Start with Level 1.')
K.quiz('m', 'Which command checks an sshd configuration for errors before reloading?', ['sshd -t', 'ssh -v', 'ls /etc/ssh', 'ping'], 0, 'Test mode.', 'sshd -T prints the effective settings.')
K.quiz('m', 'Which package gives automatic security updates on Ubuntu?', ['dnf-automatic', 'unattended-upgrades', 'yum-cron', 'apt-mirror'], 1, 'Unattended.', 'dnf-automatic is the Fedora and RHEL equivalent.')
K.quiz('m', 'Something stops working with SELinux. What is the right response?', ['setenforce 0 for good', 'Read the AVC denial and fix the label or rule', 'Reinstall Linux', 'Disable the firewall'], 1, 'Read the denial.', 'Turning it off removes a whole layer of defence.')
K.quiz('m', 'What do fail2ban’s defaults do?', ['Ban after 1 failure forever', 'Ban an address for 10 minutes after 5 failures within 10 minutes', 'Nothing', 'Delete accounts'], 1, '5, 10, 10.', 'Useful, but keys only is the real fix.')
K.quiz('h', 'Why is an unexpected SUID program a concern?', ['It is slow', 'It runs with its owner’s rights, often root, whoever starts it', 'It cannot run', 'It uses more disk'], 1, 'Owner’s rights.', 'Keep a short known list.')
K.quiz('h', 'What does systemd-analyze security show?', ['Disk usage', 'An exposure score for each service, from 0 locked down to 10 exposed', 'CPU load', 'Open ports'], 1, 'Exposure.', 'Use it to tighten unit files.')
K.quiz('h', 'Which auditd rule records changes to /etc/sudoers?', ['-w /etc/sudoers -p wa -k sudoers', 'ufw allow sudoers', 'chmod 777 /etc/sudoers', 'sshd -T'], 0, 'Watch, write and attribute.', 'Search later with ausearch -k sudoers.')
K.quiz('x', 'How was the xz utils backdoor (CVE-2024-3094) noticed?', ['A virus scanner', 'An engineer noticed SSH logins about half a second slower and investigated', 'A public exploit', 'A firewall alert'], 1, 'Slow logins.', 'Careful observation stopped it before stable releases.')
K.quiz('x', 'Which OpenSSH version fixed regreSSHion (CVE-2024-6387)?', ['7.4', '8.0', '9.8p1', '6.0'], 2, '2024 release.', 'LoginGraceTime 0 was a temporary mitigation.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A firewall allows ports 22 and 443 out of 65,535 TCP ports. How many TCP ports are closed?', '65533', '65,535 &minus; 2.', ['Total ports: 65,535.', 'Allowed: 2.', eq('65,533 closed')], check=65533)
K.calc('e', 'Lynis gave a hardening index of 58. After hardening it shows 81. By how many points did it improve?', '23', '81 &minus; 58.', ['After: 81.', 'Before: 58.', eq('23 points')], check=23)
K.calc('e', 'A team has 40 servers and 30 pass the baseline. What percent pass?', '75', '30 / 40.', ['Passing: 30.', '/ 40 = 0.75.', eq('75%')], check=75)
K.calc('m', 'fail2ban bans for 10 minutes. How many bans can one address get in a day if it keeps trying?', '144', '24 &times; 60 / 10.', ['Minutes in a day: 1,440.', 'Each ban lasts 10 minutes.', eq('1,440 / 10 = 144')], check=144)
K.calc('m', 'A critical patch must be applied within 7 days. It was released on day 3 and applied on day 12. How many days late?', '2', '(12 &minus; 3) &minus; 7.', ['Days taken: 12 &minus; 3 = 9.', 'Allowed: 7.', eq('2 days late')], check=2)
K.calc('m', 'An SSH server allows MaxAuthTries 3 per connection and a scanner opens 20 connections. How many password guesses at most?', '60', '3 &times; 20.', ['Tries per connection: 3.', 'Connections: 20.', eq('60 guesses')], check=60)
K.calc('h', 'With passwords off, each key sign in needs the private key. A scanner tries 1,000,000 random 256 bit keys. Roughly what power of 2 is the key space?', '256', 'A 256 bit key has 2^256 options.', ['Each bit doubles the options.', '256 bits.', eq('2^256, so the answer is 256')], check=256)
K.calc('h', 'A fleet of 200 servers takes 6 minutes each to patch by hand. With automation all are done in 30 minutes. How many minutes are saved?', '1170', '200 &times; 6 &minus; 30.', ['By hand: 200 &times; 6 = 1,200 minutes.', 'Automated: 30 minutes.', eq('1,200 &minus; 30 = 1,170')], check=1170)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('sshcheck', 'e', 'An SSH config checker',
         '<p>Write <code>problems(text)</code>. text holds sshd_config lines such as <code>PermitRootLogin yes</code>. Return a sorted list of the setting names (lower case) that are wrong. Wrong means: permitrootlogin is not <code>no</code>, or passwordauthentication is not <code>no</code>. A missing line counts as wrong.</p>',
         '''
def problems(text):
    # your code here
    pass
''', [('problems("PermitRootLogin yes\\nPasswordAuthentication no")', ['permitrootlogin']),
      ('problems("PermitRootLogin no\\nPasswordAuthentication no")', []),
      ('problems("Port 22")', ['passwordauthentication', 'permitrootlogin'])],
         '''
def problems(text):
    have = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            have[parts[0].lower()] = parts[1].lower()
    bad = [k for k in ("permitrootlogin", "passwordauthentication") if have.get(k) != "no"]
    return sorted(bad)
''', 'Read each line into a dictionary, then compare the two keys with "no".', '<p>Config checks like this run in CI pipelines before a change reaches a server.</p>')
K.assign('failcount', 'm', 'A failed sign in counter',
         '<p>Write <code>to_block(lines, limit)</code>. Each line may contain <code>Failed password for ... from IP port</code>. Count failures per IP address and return a sorted list of addresses with at least limit failures.</p>',
         '''
import re

def to_block(lines, limit):
    # your code here
    pass
''', [('to_block(["Failed password for root from 203.0.113.7 port 1 ssh2"] * 5, 5)', ['203.0.113.7']),
      ('to_block(["Failed password for root from 203.0.113.7 port 1 ssh2"] * 4, 5)', []),
      ('to_block(["Accepted publickey for asha from 198.51.100.2 port 2 ssh2"], 1)', [])],
         '''
import re
from collections import Counter

def to_block(lines, limit):
    c = Counter()
    for line in lines:
        m = re.search(r"Failed password for .*? from (\\S+)", line)
        if m:
            c[m.group(1)] += 1
    return sorted(ip for ip, n in c.items() if n >= limit)
''', 'Use re.search with a group for the address, and a Counter.', '<p>This is the core of fail2ban and of many SIEM rules.</p>')

K.must('Why', 'Scanners find new servers in minutes. Mirai 2016 default passwords, xz utils backdoor CVE-2024-3094, regreSSHion CVE-2024-6387 fixed in OpenSSH 9.8p1.')
K.must('Baseline', 'CIS Benchmark Level 1 everywhere, Level 2 for sensitive systems, DISA STIG for government. Check with Lynis or OpenSCAP, apply with Ansible.')
K.must('SSH and surface', 'PermitRootLogin no, PasswordAuthentication no, AllowGroups, MaxAuthTries 3, sshd -t. Remove unused services, default deny firewall with ufw or firewalld.')
K.must('Patching and privilege', 'unattended-upgrades or dnf-automatic, reboot window, stable releases. Own accounts, visudo, short SUID list, pam_faillock, apps as their own users.')
K.must('Contain and watch', 'AppArmor or SELinux enforcing, systemd sandboxing, sysctl baseline, AIDE, auditd rules, central logs, fail2ban as an extra.')

T = K.topic(
    slug='eh-linux', topic='eh-linux', step=(1, 'Credentials and hardening', 'eh-i1', 'Storing passwords and secrets safely, and hardening Linux and Windows computers.', 'Identity and endpoint defence'),
    title='Linux hardening: SSH, firewalls, patching, least privilege, AppArmor and SELinux, and audit logging', short='Linux hardening', badge='1.2', minutes=85,
    lead='How defenders make a Linux server safe to put on the internet: CIS baselines, SSH keys only, fewer services, a default deny firewall, automatic updates, least privilege, mandatory access control, kernel settings, file integrity and audit logging.',
    desc='Linux hardening, CIS Benchmark, Lynis, OpenSCAP, SSH hardening, sshd_config, PermitRootLogin, PasswordAuthentication, ufw, firewalld, unattended-upgrades, dnf-automatic, sudo, SUID, AppArmor, SELinux, systemd sandboxing, sysctl, AIDE, auditd, fail2ban, xz utils backdoor, regreSSHion, Mirai',
    summary='Why servers need hardening, baselines, SSH, attack surface, patching, least privilege, AppArmor and SELinux, kernel settings, logging, setup steps and team roles.',
    keywords=['Linux hardening', 'CIS Benchmark', 'SSH hardening', 'SELinux', 'AppArmor', 'auditd'],
    recap='<p>Start from a CIS baseline, lock SSH to keys, close unused doors, patch automatically, keep privileges small, keep AppArmor or SELinux on, and log changes centrally.</p>',
    added='2026-12-02')
