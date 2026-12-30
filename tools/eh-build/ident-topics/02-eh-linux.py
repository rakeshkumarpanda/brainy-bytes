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
<h3>Moving into the house on the main road</h3>
<p>You have bought a small house. It stands on a busy road, thousands of people go past it each day. When the keys are handed over, everything is open, so that the craftsmen could get in. The cellar window, the terrace door, the garage. In the garden there is still a ladder. The previous owner had been practical.</p>
<p>You would not go on holiday on the same day. First you would go round once.</p>
<p>A new server is this house. It is put onto the internet, and the road in front of it is very busy. After a few minutes the first one comes past and tries the handle. This is not a person who has anything against you. They are programs that go along all the roads, day and night, and try each door.</p>
{risk('An unhardened Linux server can be taken over through weak SSH settings, default or reused passwords, unpatched software or services that should not be running, and without logging nobody notices. A single server is often the step into the rest of the network.')}
{wwh('Linux hardening means reducing what is exposed, tightening sign in and permissions, patching quickly and logging changes.',
     'Linux runs most servers and devices, and scanners find weak ones automatically within minutes of going online.',
     'Follow a baseline such as the CIS Benchmark: secure SSH, a default deny firewall, automatic security updates, AppArmor or SELinux, least privilege, audit logging, then check with Lynis or OpenSCAP.')}
<h3>Three things that happened</h3>
<p>In 2016 hundreds of thousands of cameras and routers were taken over because they still had the password from the factory. Nobody had to be clever for this. The program was called Mirai and had a list of about 60 pairs of names and passwords.</p>
<p>In March 2024 there was the matter with xz. A developer, Andres Freund, noticed that logging in took half a second longer than usual. He could have shrugged his shoulders. In July 2024 a mistake was found in SSH itself, the door through which nearly all administrators go. Whoever had automatic updates did not have to do anything.</p>
<p>In the three stories three things helped. Changing what came from the factory. Knowing what normal feels like. Letting updates come by themselves.</p>
{viz('ehlinux')}
<h3>Six checks</h3>
<p>In the animation choose &ldquo;set up in a hurry&rdquo; and go through the six points. All of them are red. Then &ldquo;Only SSH tightened&rdquo;. Somebody has put a good lock on the front door, and the cellar window is still open. Then the full baseline, all green.</p>
<p>The last sentence of the first run says what comes first. SSH, the firewall and the updates. These are the three that the programs on the road are looking for.</p>
''', kw=['Linux hardening', 'server hardening', 'Mirai', 'default passwords', 'xz utils backdoor', 'CVE-2024-3094', 'Andres Freund', 'regreSSHion', 'CVE-2024-6387', 'OpenSSH 9.8p1', 'attack surface'])

K.lesson('baseline', 'Start from a baseline: CIS Benchmarks and friends', f'''
<h3>The list that hangs in every holiday home</h3>
<p>You do not have to think up for yourself what one has to look at in a house. There are lists. For Linux one of the best comes from an organisation called CIS. It is free of charge, and people from many companies have written on it. For each point it says what, why and how.</p>
{table(['Resource', 'What it gives you', 'Good for'], [
    ['CIS Benchmark Level 1', 'Practical settings that rarely break things', 'Every server'],
    ['CIS Benchmark Level 2', 'Stricter settings, more care needed', 'Sensitive data, regulated systems'],
    ['DISA STIG', 'US government configuration guides', 'Government and defence work'],
    ['OpenSCAP or Ubuntu Security Guide', 'Automatic scan and report against a profile', 'Proving compliance'],
    ['Lynis', 'Quick audit with a hardening index and tips', 'Fast checks on any Linux system'],
    ['Ansible or another configuration tool', 'Applies the same settings everywhere', 'Keeping many servers identical']])}
<h3>Level 1 and level 2</h3>
<p>The first level contains what fits practically everywhere. Lock the door, close the window, move the ladder away. Hardly anything breaks from it. The second is for houses in which something valuable is standing. Bars on the cellar window. That is safer, and one now has to think about how one gets the bicycle out.</p>
<p>Many people immediately begin with the second level, since it sounds better. Then after a week something no longer works, nobody knows which of the 200 settings it is, and in the end everything is switched off again. Begin with the first, leave it running for a month, and then think about whether you need individual points from the second.</p>
<h3>Writing it down in such a way that it can be repeated</h3>
<p>With one house one goes round oneself. With 40 one writes a script that does it, with Ansible for example. Then the forty-first is finished in five minutes and is precisely like the others. If a new insight comes along, then one changes one line and it applies to all of them. And it answers a question that is otherwise never answered: why was this set in this way? In the script there is a comment beside it.</p>
{note('Test a baseline on a copy first. A Level 2 rule can block something your application needs, and it is better to learn that in the lab than in production.', 'tip')}
''', kw=['CIS Benchmarks', 'Level 1', 'Level 2', 'DISA STIG', 'OpenSCAP', 'Ubuntu Security Guide', 'usg', 'Lynis', 'hardening index', 'Ansible', 'baseline'])

K.lesson('ssh', 'Locking down SSH', f'''
<h3>The front door</h3>
<p>SSH is the door through which administrators go into the server. If one is careful with only one single thing, then with this one.</p>
<p>At the door there may be two kinds of lock. A number lock, that is the password. Everybody who comes past can try, and they do try, thousands of times a night. Or a lock for a proper key. Then there is nothing to try. Whoever does not have the key stands before a wall.</p>
{run('sshd_audit')}
<h3>Five settings</h3>
<p>Root may log in: no. <code>root</code> is the owner of everything, and each server has one. So whoever tries already knows the name. If instead everybody comes with their own name and then says, &ldquo;I need more rights now,&rdquo; then in the log it says who that was.</p>
<p>With a password: no. Third line, a side entrance through which passwords would still be possible. It is often forgotten. Then everybody believes that passwords are off, and they are not. Attempts: three instead of six. And the last one, a function for showing windows from far away. On a server nobody needs it.</p>
{show('A hardened SSH drop in file', SSHD, {2: 'No direct root sign in. Use your own account, then sudo.', 3: 'Keys only, so there is nothing to guess.', 7: 'Only members of this group may use SSH.', 9: 'Unauthenticated connections are dropped after 30 seconds.'}, 'text')}
{versus('SSH sign in methods', ['', 'Password', 'SSH key', 'Hardware security key'], [
    ['Can be guessed from the internet', 'Yes', 'No', 'No'],
    ['Stolen file is enough on its own', 'Not a file', 'Yes, unless it has a passphrase', 'No, the device must be touched'],
    ['Set up effort', 'None', 'Low', 'Medium'],
    ['Recommended', 'No', 'Yes', 'Best for admins']],
    'Turn password sign in off once every user has a key.')}
<h3>How not to lock yourself out</h3>
<p>Everybody does this once. Therefore three rules. First set up the key and test it, and only after that switch off the passwords. While you are changing something, leave one connection open. If the new one does not work, you are still sitting in the old one. And before restarting, <code>sshd -t</code>. It checks whether the file is correct and changes nothing.</p>
<p><code>sshd -T</code>, with a capital T, shows what really applies. This is not the same as what is in your file. There may be another file that says the opposite and is read first.</p>
''', kw=['SSH hardening', 'sshd_config', 'sshd_config.d', 'PermitRootLogin', 'PasswordAuthentication', 'KbdInteractiveAuthentication', 'MaxAuthTries', 'AllowGroups', 'X11Forwarding', 'LoginGraceTime', 'sshd -t', 'sshd -T', 'SSH keys', 'FIDO2 security key', 'bastion host'])

K.lesson('surface', 'Fewer doors: services, ports and the firewall', f'''
<h3>Doors that nobody uses</h3>
<p>In an old house there is often a door that was used for coal deliveries. Nobody has needed it for forty years. It is rotten, and the lock is from 1920. The best thing one can do with it is not a new lock. One bricks it up.</p>
<p>On a server these are programs that are waiting for someone to knock. A print service, although there is no printer. A test database. An administration page that somebody tried out in the spring.</p>
{steps('Shrinking the attack surface', ['List listening ports with <code>ss -tulpn</code> and running services with systemctl.',
       'Disable and remove services the server does not need.',
       'Make databases and admin panels listen only on 127.0.0.1 or a private network.',
       'Set a default deny inbound firewall and allow only the needed ports.',
       'Check from outside, for example from another lab machine, that only those ports answer.'])}
<h3>Looking at the list</h3>
<p><code>ss -tulpn</code> is the most honest command in this chapter. It shows who is listening and at which address. Go through each line and ask, &ldquo;What is that?&rdquo; If nobody knows, then look it up. If nobody needs it, away with it.</p>
<p>Look at the address in particular. <code>0.0.0.0</code> means, &ldquo;I listen to everybody.&rdquo; <code>127.0.0.1</code> means, &ldquo;Only to people in the house.&rdquo; A database that belongs to an app on the same machine needs only the second. Whole collections of customer data have ended up on the internet because of this one difference.</p>
{show('A default deny firewall with ufw', UFW, {1: 'Block every incoming connection unless a rule allows it.', 3: 'Allow SSH before enabling, so you do not lock yourself out.', 4: 'Allow HTTPS for the web server.'}, 'bash')}
<h3>In this order</h3>
<p>Line 3 comes before the last line. First allow SSH, then switch on. Otherwise you have shut yourself out of your own house, and the next line that you read is the telephone number of your provider.</p>
<p>Afterwards look from the outside, from a second machine. From inside a house one cannot tell whether the window is really closed.</p>
''', kw=['attack surface', 'ss -tulpn', 'systemctl', 'disable services', 'ufw', 'firewalld', 'nftables', 'default deny', 'security groups', 'listening ports'])

K.lesson('patch', 'Patching quickly and safely', f'''
<h3>The recall</h3>
<p>A letter comes from the car manufacturer. The brakes of a certain series have a defect, please come to the workshop. Everybody has got the letter. The people who read in the newspaper about which series it is, also know that it exists. Now it matters who goes to the workshop on Tuesday and who puts the letter on the pile.</p>
<p>Most break-ins happen through holes for which there was already a repair. It is not the unknown that is dangerous but the pile.</p>
{run('patch_sla')}
<h3>Four letters on the pile</h3>
<p><code>openssh-server</code>, critical, nine days old. We had set ourselves seven. Two days too late, and it is the front door. Next, <code>libxml2</code>, serious, five days, still in the time. <code>curl</code>, medium, 41 days, eleven too late. <code>vim</code> is harmless.</p>
<p>The policy behind it consists of three numbers. Critical within a week, serious within two or so, medium within a month. It does not matter much whether it is seven days or five. What matters is that somebody decided it beforehand. Then nobody discusses it on a Friday at five. One looks, and it is overdue or it is not.</p>
{table(['Distribution family', 'Automatic security updates', 'Check what is pending'], [
    ['Ubuntu, Debian', '<code>sudo apt install unattended-upgrades</code> then <code>sudo dpkg-reconfigure -plow unattended-upgrades</code>', '<code>apt list --upgradable</code>'],
    ['Fedora, RHEL, Rocky, Alma', '<code>sudo dnf install dnf-automatic</code>, set <code>apply_updates = yes</code> in <code>/etc/dnf/automatic.conf</code>, enable its timer', '<code>dnf check-update --security</code>'],
    ['Any', 'Reboot after kernel updates, or use live patching', '<code>needs-restarting -r</code> on RHEL family, <code>/var/run/reboot-required</code> on Ubuntu']])}
<h3>Let it happen by itself</h3>
<p>For security updates the answer is, automatically, at night. &ldquo;But something could break!&rdquo; Yes. It happens, rarely. Compare it with the other thing. A machine that hiccups at night is annoying. One in which somebody has been sitting for three weeks is something else.</p>
<p>Some updates only become effective after a restart. With the kernel this is so. Thus a server that proudly says &ldquo;running for 700 days&rdquo; is not a sign of quality. For 700 days it has not received a new heart.</p>
''', kw=['patching', 'unattended-upgrades', 'dnf-automatic', 'security updates', 'kernel updates', 'live patching', 'reboot', 'patch SLA', 'stable release'])

K.lesson('privilege', 'Least privilege: users, sudo and file permissions', f'''
<h3>Who has which key</h3>
<p>In a school the caretaker has a large bunch of keys, the teachers have one for their classroom and the staff room, and the pupils none. If a pupil loses their locker key, then this is annoying. If the caretaker loses the bunch, then 80 locks have to be changed. So he does not carry it with him when he goes to buy bread.</p>
{run('perms')}
<h3>Five files</h3>
<p>The first line looks dangerous and is fine. <code>passwd</code> has the letter s, which means that it runs with the rights of its owner. It has to, otherwise nobody could change their own password.</p>
<p>The second is the bad one. <code>backup.sh</code> may be changed by everybody, <code>rwxrwxrwx</code>. And who runs the backup? Usually root, every night at three. So everybody who has any account on this machine may write into a file what the owner of everything is to do at three o&rsquo;clock. It is a small slip of paper on the caretaker&rsquo;s desk with &ldquo;To do&rdquo;, and there is a pen beside it.</p>
<p>The fourth: a program under <code>/opt</code> with the same s as the first one. But nobody expects it there. Perhaps somebody made it easy for themselves. Look into it.</p>
{table(['Check', 'How', 'Why'], [
    ['Who has sudo', '<code>getent group sudo wheel</code> and files in <code>/etc/sudoers.d/</code>', 'Admin rights only for those who need them'],
    ['Unexpected SUID programs', '<code>find / -xdev -perm -4000 -type f</code>', 'They run with root rights if owned by root'],
    ['World writable files', '<code>find / -xdev -type f -perm -0002</code>', 'Anyone could change them'],
    ['Accounts with empty passwords', '<code>sudo awk -F: \'($2 == "") {print $1}\' /etc/shadow</code>', 'Should be none'],
    ['Users with UID 0', '<code>awk -F: \'($3 == 0) {print $1}\' /etc/passwd</code>', 'Only root should have UID 0']])}
<h3>Each program its own account</h3>
<p>An app does not run as root, and it does not run with the same account as another app either. If somebody breaks into the one, then they are standing in this one room. They see its files and nothing else. This costs one line when setting it up, and it is the reason why some break-ins are over after ten minutes.</p>
''', kw=['least privilege', 'sudo', 'visudo', 'sudoers', 'SUID', 'SGID', 'file permissions', 'world writable', 'pam_faillock', 'service accounts', 'UID 0', '/etc/shadow'])

K.lesson('mac', 'Mandatory access control and service sandboxing', f'''
<h3>The apprentice in the pharmacy</h3>
<p>A new apprentice is allowed to sort the shelves. He has a key to the shop. He could, if he wanted to, also open the cupboard with the strong medicines, since the key fits. So there is a second rule that does not depend on the key. &ldquo;Apprentices do not go to this cupboard. No matter who gave them the key.&rdquo;</p>
<p>This is mandatory access control. The ordinary rights say, &ldquo;This file belongs to that account.&rdquo; The second rule says, &ldquo;The web server only reads in this folder and writes in that one, and it does not open anything else, even if its account would be allowed to.&rdquo;</p>
{table(['Tool', 'Distributions', 'Check status', 'When something is blocked'], [
    ['AppArmor', 'Ubuntu, Debian, SUSE', '<code>sudo aa-status</code>', 'Read the DENIED line in the logs, then adjust the profile'],
    ['SELinux', 'RHEL, Fedora, Rocky, Alma', '<code>getenforce</code> or <code>sestatus</code>', 'Read the AVC denial with <code>ausearch -m avc</code>, then fix labels or booleans'],
    ['systemd sandboxing', 'Any modern distribution', '<code>systemd-analyze security</code>', 'Relax one option at a time and retest']])}
<h3>The bad habit</h3>
<p>In many forums there stands under a question the answer, &ldquo;Simply switch off SELinux, then it works.&rdquo; This is like taking the battery out of the smoke detector because it beeps when one is frying. It really does stop beeping.</p>
<p>In the log it says precisely what was refused. "Web server wanted to read <code>/data/photos</code>." So one permits this one thing. It takes ten minutes, and after that it works and the protection is still there.</p>
{show('Sandboxing a service with systemd', UNIT, {3: 'Run as its own user, never root.', 4: 'The program cannot gain more rights later, for example through SUID files.', 5: 'The whole system is read only for this service.', 8: 'Only this folder may be written.', 9: 'Empty, so the service gets no special kernel capabilities.'}, 'text')}
<h3>A small cage in ten lines</h3>
<p>This also works without a large system. In the file with which a service is started one writes down what it needs. Line 5, the entire system can only be read. Line 8, only this one folder may be written. Line 9 is empty, and this is on purpose, &ldquo;No special rights at all.&rdquo;</p>
<p><code>systemd-analyze security</code> gives each service a mark from 0 to 10. Ten is wide open. Do not be alarmed, on a fresh system there is a lot of red. Take the service that is reachable from outside and get it from 9 to 4. That is an hour well spent.</p>
''', kw=['mandatory access control', 'MAC', 'AppArmor', 'aa-status', 'SELinux', 'enforcing', 'setenforce', 'AVC denial', 'systemd sandboxing', 'NoNewPrivileges', 'ProtectSystem', 'PrivateTmp', 'systemd-analyze security', 'exposure score'])

K.lesson('kernel', 'Kernel settings and file integrity', f'''
<h3>The screws behind the panel</h3>
<p>In every house there is a cabinet with small levers. Hot water, circulation, frost protection. One does not have to understand all of them. For six there is a recommendation, one sets them once and closes the door.</p>
{run('sysctl_check')}
<h3>Four of six</h3>
<p>Four levers are not in the right position. The first, &ldquo;Do not forward any packets.&rdquo; A server is not a router. If it passes on what is not for it, then somebody can go through it to other places. The second and the third have to do with letting oneself be told new routes and believing wrong senders. The fourth, that programs with special rights do not leave a copy of their memory behind when they crash. In this copy there could be passwords.</p>
<p>Put them into a file, then they are still there after the restart. If one only types them in, then they are gone the next time.</p>
<h3>A photograph of everything</h3>
<p>The second half of this lesson is a photograph. A program goes over all the important files and calculates a fingerprint of each. On the next day it does it again and compares.</p>
{setup('AIDE file integrity in a lab', [
    ['Install', '<code>sudo apt install aide</code> or <code>sudo dnf install aide</code>'],
    ['Create the first fingerprint database', '<code>sudo aideinit</code> on Debian and Ubuntu, or <code>sudo aide --init</code> then move the new database into place as the documentation says'],
    ['Check later', '<code>sudo aide --check</code>, usually from a daily timer, and send the report to the team'],
    ['After planned changes', 'Update the database so only unexpected changes are reported']])}
<p>If on Tuesday at 4 a system file is different, although there was no update, then somebody was there. No matter how clever they were. The last line in the instructions is the important one in practice. After each update one takes a new photograph. Otherwise on the next day there are 340 differences in the report, on the day after as well, and on the third nobody opens it any more.</p>
<p>Keep the photograph somewhere else. Whoever has got in and finds it could exchange it.</p>
''', kw=['sysctl', 'kernel hardening', 'ip_forward', 'accept_redirects', 'rp_filter', 'tcp_syncookies', 'randomize_va_space', 'ASLR', 'suid_dumpable', 'file integrity monitoring', 'AIDE', 'sysctl.d'])

K.lesson('logging', 'Logging and detection on Linux', f'''
<h3>The guest book at the front door</h3>
<p>It is not only important who was refused but also who was let in, and what they did after that.</p>
{run('authlog')}
<p><code>203.0.113.7</code>, five failures, blocked for ten minutes. <code>198.51.100.20</code>, one failure, this is somebody with cold fingers. On a server on the internet this list is always long. Do not let it frighten you, it is the noise of the road. The last sentence of the program says it: without password logins all of these attempts are only noise. Then the interesting line is a quite different one, the one with &ldquo;accepted&rdquo;.</p>
{show('auditd rules that watch key files', AUDIT, {2: 'Write or attribute changes to /etc/passwd are recorded with the tag identity.', 4: 'Any change to who may use sudo.', 7: 'New SSH keys for root are a classic way to keep access.'}, 'text')}
<h3>What one really wants to know</h3>
<p>The rules here put a small bell on six or seven files. Whoever changes <code>/etc/passwd</code> rings it. This is where the accounts are. Whoever changes who may use <code>sudo</code> rings it. And line 7, new keys for root.</p>
<p>This last one is the best sign of all. Somebody who has got in wants to be able to come back. The simplest way is to put their own key on the ring. It is one single line in one single file. If one is not looking, then nobody sees it, and one can exchange all the passwords as often as one likes.</p>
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
<h3>Do it yourself once, from beginning to end</h3>
<p>Everything in this chapter becomes real only when you have done it by hand once. In a virtual machine nothing can happen. Take a snapshot before you start, then you can go back with one click.</p>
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
<h3>The two numbers</h3>
<p>Write down the index that Lynis gives you before and after. A fresh Ubuntu is often around 60. After the eight steps it is perhaps 75 to 80. The aim is not 100. The last points cost a lot of effort and are often not suited to your machine. What counts is that you can say for each remaining point why it is as it is.</p>
''', kw=['setup', 'VirtualBox', 'Ubuntu Server LTS', 'Lynis', 'ssh-copy-id', 'snapshot', 'ufw', 'unattended-upgrades', 'auditd', 'journalctl', 'ausearch'])

K.lesson('teams', 'Red, Blue and Purple on Linux servers', f'''
<h3>The forgotten machine</h3>
{teams('With written permission and an agreed scope, checks the organisation’s servers against the baseline, looks for weak SSH settings, missing patches and risky permissions, and reports what an outsider could reach.',
       'Applies the CIS baseline with a configuration tool, keeps SSH key only, runs firewalls, automatic updates, AppArmor or SELinux, auditd and central logging, and fixes findings within the patch policy.',
       'Agrees harmless tests, such as adding a test key to a lab server’s authorized_keys or creating a test cron entry, and checks that the alert reaches the SOC with the right details.')}
<p>In most tests Red finds nothing exciting on the ten important servers. These are looked after, they have the baseline, and the updates come at night. Then Red asks, "And what is the one with the name <code>test-alt</code>?" There is silence in the room.</p>
<p>It was set up three years ago in order to try something out. It is still running. It has none of what this chapter is about, since it &ldquo;is only for testing&rdquo;. It is standing in the same network as the ten others.</p>
<p>So the most useful question in the whole team is not how safe the servers are but how many there are. Compare the list in your head with what is really answering in the network. Each machine that is on the second list and not on the first is a gift that you make to somebody.</p>
''', kw=['red team', 'blue team', 'purple team', 'configuration management'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Updates on, SSH keys, no root sign in, firewall on.</p>',
    '<p>CIS Level 1, least privilege, sudo rules, AppArmor or SELinux enforcing, Lynis checks.</p>',
    '<p>Ansible or similar for every server, auditd and central logs, AIDE, patch SLAs, OpenSCAP reports.</p>',
    '<p>Hardened golden images, immutable servers, systemd sandboxing everywhere, supply chain checks on packages.</p>')}
{grow('Explain why a fresh server needs hardening.', 'Harden and audit a server yourself.', 'Keep a whole fleet hardened and watched.')}
<h3>What one hour is worth</h3>
<p>By hand the points of this chapter cost about three hours per server. With 40 servers this is 120 hours, three working weeks. And since everybody does it a little differently, afterwards there are 40 slightly different houses.</p>
<p>As a script it costs perhaps 20 hours once, including the tests. Then five minutes per server. For 40 this is just over three hours.</p>
{f"By hand {40*3} hours, with a script {20 + 40*5/60:.0f} hours, and the next server costs 5 minutes instead of 3 hours"}
<p>From about the eighth machine onwards the script is worthwhile. In truth from the second one, since you will have to do the whole thing again as soon as a new version of the system comes out.</p>
<h3>A second example: the boat before the winter season</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Lofoten Islands in the north of Norway the great season for cod begins in January. It is dark, it is cold, and one goes out all the same. Ingrid Solbakk has a boat of eleven metres, the Havbris. In December it lies in the harbour for a week, and nobody goes out.</p>
<p>&ldquo;In summer you can forget things,&rdquo; says Ingrid. &ldquo;In January the sea finds each of them.&rdquo;</p>
<p>First everything goes off the boat that is not needed. The barbecue. The second set of fishing rods for guests. A hatch at the front that her father had once put in, because he had wanted to store potatoes there. She had it welded shut. &ldquo;I never use it. The water would use it.&rdquo;</p>
<p>Then she goes through the list from the insurance company. In the first year she had found it silly, 70 points, she had grown up on boats! At point 23 it said, &ldquo;Check the hose clamps on the sea water intake.&rdquo; She had never in her life looked there. One of them came off in her hand.</p>
<p>The engine room has a door with a lock. The two young people who go out with her have a key for the cabin and the gear. Not for the engine room. &ldquo;Not because of them,&rdquo; she says. &ldquo;Because someone is always looking for a place to put something.&rdquo; Last year a wet jacket was lying on the exhaust pipe.</p>
<p>There are messages from the manufacturer of the engine. &ldquo;Change valve, series 2019 to 2021.&rdquo; Some of her colleagues collect them until spring. Ingrid has a rule. If it says &ldquo;danger&rdquo;, then within a week. If not, then before Easter. She does not consider it each time. &ldquo;If I consider it, then I always find that the weather is too good for the workshop.&rdquo;</p>
<p>On the last day she takes photographs. The bilge, the shafts, all the clamps. Every Sunday during the season she goes down with the pictures on her telephone and compares. In February one clamp was sitting a finger&rsquo;s breadth further to the left. Nobody had touched it. It had moved by itself, a little every day. That week the wind reached 24 metres per second.</p>
<p>And she listens. The Havbris hums, says Ingrid, when everything is right, on a particular note. One morning it was half a tone too low. The boy said, &ldquo;I don&rsquo;t hear anything.&rdquo; They turned back. It was a rope in the propeller, thin, almost nothing. Two hours further out it would have been a great deal.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Linux is safe by itself, one does not need to do anything.&rdquo; It is built well, that is true. But the house on the main road is also built well, and still the cellar window is open. Mirai lived on Linux devices. SSH with a password is on Linux. What makes it safe is the round through the house on the first day and then a small one each week.</p>
''', kw=['beginner', 'expert', 'golden image', 'immutable infrastructure'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go round your own flat with the eyes of somebody who does not live there. Which window can be opened from outside? What is lying about that could be used as a ladder? Who has a key about whom you have not thought for years?</p>
<p>Then do the same for one device that is running all the time. The router, the small computer in the cupboard, the network disk. Three questions are enough. Does it still have the password from the factory? Does it get updates? And does it have to be reachable from outside? The first two you will be able to answer immediately. For the third most people have to look it up, and that is precisely why it is the most important one.</p>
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
