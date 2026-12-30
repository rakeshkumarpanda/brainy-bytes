# System administration 1.1: users, groups and sudo. /etc/passwd, /etc/shadow, /etc/group and their fields, UID
# ranges from /etc/login.defs, useradd, adduser, usermod -aG, groupadd, passwd, chpasswd, chage, userdel, getent,
# id, sudo, su, sudo -i, sudo -u, sudo -l, visudo, /etc/sudoers.d, secure_path and the auth log. Sources: passwd(5),
# shadow(5), group(5), login.defs(5), useradd(8), usermod(8), userdel(8), groupadd(8), passwd(1), chage(1),
# chpasswd(8), getent(1), sudo(8), sudoers(5), visudo(8), su(1), the Debian adduser(8) manual.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('accounts', 'Accounts: users, groups and the files behind them', f'''
<h3>The list at the porter&rsquo;s lodge</h3>
<p>In a large office building a porter sits at the entrance. In front of him lies a list: name, number of the badge, department, office. He does not know anybody personally. If somebody comes, he looks at the badge, finds the number in the list, and then knows who it is and where they belong. If you scratched the photo off and only the number remained, the doors would still open. The doors know only numbers.</p>
<p>Linux works like this too. For you, your account is called <code>anna</code>. For the kernel you are <code>1000</code>. This number is called the UID. Every file on the disk has a UID written on it, not a name. When <code>ls -l</code> shows you a name, it has looked it up in the list just a moment before.</p>
<p>You notice this if an account is deleted. Its files remain, and in place of the name there suddenly stands a number, 1002 for instance. And here it becomes interesting: if somebody new later receives the number 1002, then all these old files belong to them. The porter has given out an old badge again, and nobody changed the locks.</p>
{table(['File', 'Holds', 'Who can read it'], [
    ['<code>/etc/passwd</code>', 'one line per account: name, UID, primary GID, comment, home folder, shell', 'everyone (mode 644)'],
    ['<code>/etc/shadow</code>', 'the password hashes and the password ageing dates', 'root and the shadow group only (mode 640)'],
    ['<code>/etc/group</code>', 'one line per group: name, GID, extra members', 'everyone (mode 644)'],
    ['<code>/etc/login.defs</code>', 'defaults for new accounts, such as UID_MIN and PASS_MAX_DAYS', 'everyone']])}
<p>There are only a few files, and all of them are simple text. <code>/etc/passwd</code> is the list itself. Despite its name there have been no passwords in it for decades. Everybody may read it, and everybody has to be able to, otherwise <code>ls</code> could not show any names. What is secret has moved to <code>/etc/shadow</code>, and only root may look in there.</p>
<p>And even there stands no password. There stands a hash, the result of a calculation that goes only in one direction. When you sign in, what you have typed is calculated in the same way, and the two results are compared. The computer itself does not know your password. It can only tell whether you know it.</p>
{table(['UID range on Debian and Ubuntu', 'Used for'], [
    ['0', 'root, the superuser. The kernel gives UID 0 every permission'],
    ['1 to 999', 'system accounts for services, such as www-data (33) for web servers'],
    ['1000 to 60000', 'people (UID_MIN and UID_MAX in /etc/login.defs)'],
    ['65534', 'nobody, an account that owns nothing']])}
<p>The order of the numbers is an agreement. 0 is root, the only one for whom the kernel makes no exceptions at all, or rather only exceptions. Up to 999 there are accounts for services. The web server has one, the mail service has one. Nobody ever signs in with them. They exist so that a web server which is attacked is allowed to touch only its own things. From 1000 on come people.</p>
{play('lx-account')}
<p>Take a line in the animation and let its fields be explained to you one by one. Then take one from the shadow file. If you have done this two or three times, the lines no longer look like a secret code but like what they are, a table with colons.</p>
{run('The account files on a real system', """getent passwd root learner
id learner
id -nG learner
ls -l /etc/passwd /etc/shadow /etc/group
cat /etc/shadow
grep -E '^(UID_MIN|UID_MAX|PASS_MAX_DAYS|ENCRYPT_METHOD)' /etc/login.defs""", note='getent reads the account databases, which are the files here but can also come from a network directory such as LDAP. id -nG lists the group names, and learner is in the sudo group, so learner may use sudo. /etc/shadow refused to open for a normal user, which protects the password hashes from guessing attacks.')}
<p>See how <code>cat /etc/shadow</code> is refused, although <code>learner</code> is in the group sudo. Being able to become root is not the same as being it at the moment. Everybody in the building works with a normal badge, including the ones who have a key to the machine room in the drawer.</p>
<p><code>getent</code> asks a little more politely than <code>grep</code>. It also asks other sources, if there are any. In a company with five thousand employees the list does not lie on every computer. There it is in a central directory, and <code>getent</code> finds it there too.</p>
''', kw=['/etc/passwd', '/etc/shadow', '/etc/group', 'UID', 'GID', 'UID 0 root', 'system account', 'login.defs', 'getent passwd', 'id command', 'password hash', 'passwd fields'])

K.lesson('manage', 'Creating, changing and removing accounts', f'''
<h3>Somebody starts, somebody leaves</h3>
<p>When a new colleague comes, there is a small procedure in every company. Badge, desk, key, a place in the car park. When somebody leaves, there ought to be a procedure too, and that is the one that gets forgotten. The key is still in somebody&rsquo;s kitchen drawer three years later.</p>
{cmdtable([
    ('useradd -m -s /bin/bash -c "Full Name" NAME', 'Create a user with a home folder (-m), a shell and a comment. Without -s, Debian and Ubuntu give /bin/sh', 'sudo useradd -m -s /bin/bash dev1'),
    ('adduser NAME', 'Debian and Ubuntu: a friendly script that asks questions, creates the home folder and sets a password', 'sudo adduser dev1'),
    ('passwd NAME', 'Set or change a password. Without a name it changes your own', 'sudo passwd dev1'),
    ('usermod -aG GROUP NAME', 'Add the user to an extra group. The change applies from the next login', 'sudo usermod -aG docker dev1'),
    ('usermod -L NAME, usermod -U NAME', 'Lock and unlock the password', 'sudo usermod -L dev1'),
    ('chage -M DAYS NAME, chage -l NAME', 'Set the maximum password age, list the ageing settings', 'sudo chage -M 90 dev1'),
    ('groupadd NAME, groupdel NAME', 'Create or delete a group', 'sudo groupadd web'),
    ('userdel -r NAME', 'Delete the user, with -r also the home folder and mail', 'sudo userdel -r dev1')])}
<p>There are two commands with nearly the same name, and the confusion is so old that nobody can put it right any more. <code>useradd</code> is the raw tool. It does precisely what you tell it, and nothing else. If you leave out <code>-m</code>, there is no home folder. <code>adduser</code> on Debian and Ubuntu is a friendly conversation that asks about everything and sets sensible defaults. By hand take adduser. In scripts take useradd, because it does not ask anything.</p>
{note('<code>usermod -G web dev1</code> without -a replaces the whole list of extra groups, so dev1 silently leaves sudo, docker and every other group. Always write -aG.', 'warn')}
<p>This warning is about a single missing letter. <code>usermod -G web dev1</code> means: these are all the groups of dev1. <code>usermod -aG web dev1</code>, with an a for append, means: this one as well. If you forget the a, dev1 is thrown out of all the others, including <code>sudo</code>. If dev1 is the only one who may become root on this computer, you have just locked the door and thrown the key inside.</p>
{run('The life of an account, run as root', """useradd -m -u 1002 -s /bin/bash -c "Dev One" dev1
getent passwd dev1
ls -la /home/dev1
groupadd -g 1003 web
usermod -aG web,sudo dev1
id dev1
passwd -S dev1
echo 'dev1:Garden.Tree.42' | chpasswd
passwd -S dev1
chage -M 90 dev1
chage -l dev1 | head -4
usermod -L dev1
passwd -S dev1
sudo -u dev1 bash -c 'whoami; cd; pwd'
userdel -r dev1
groupdel web
id dev1""", root=True, note='useradd -m copied the files of /etc/skel into the new home folder. passwd -S printed L (locked) until chpasswd set a password, then P, then L again after usermod -L. The fifth field of passwd -S is the maximum age, now 90 days. userdel -r removed the home folder and warned that dev1 had no mail spool.')}
<p>Here you see an entire life in one box. Created. Put into groups. A password set. A maximum age for the password agreed. Locked. Deleted.</p>
<p>Look at the letters after <code>passwd -S</code>. <code>L</code> is locked. That is the state directly after creation, because without a password nobody can come in. <code>P</code> means there is a password. After <code>usermod -L</code> it is L again.</p>
<p>And then something that surprises many people: after the locking, <code>sudo -u dev1</code> works all the same. Locking applies to the password, and to nothing else. If dev1 has stored an SSH key, they can also still come in from outside. So if you want to lock somebody out for real, the password is not enough. You set an expiry date for the account, <code>usermod -e 1 dev1</code>, and you take away the keys.</p>
<p>A few files lie in the new home folder at once. They come from <code>/etc/skel</code>, for skeleton. Whatever you put in there, every new account receives. That is the welcome folder on the new desk.</p>
{note('chpasswd reads name:password lines from standard input, which suits scripts. Never put a real password in a command line on a shared machine, because other users can see running commands with ps.')}
<h3>Groups are doors and not titles</h3>
<p>People often misunderstand groups. They look like departments, and so somebody creates one for each department and then finds that it does not help with anything. A group is useful when there is a door that belongs to it: a folder, a device, a rule in sudoers. Whoever is in the group may go through it.</p>
<p>Suppose three people are to work together on the website. You create the group <code>web</code>, give the folder to it with <code>chgrp -R web /srv/www</code>, and let the group write in it with <code>chmod -R g+w</code>. Now all three can work on it, and nobody needs sudo for it. One small thing is still missing. If dev1 creates a new file in there, it belongs to the group of dev1, and the others cannot change it. The remedy is the setgid bit on the folder, <code>chmod g+s /srv/www</code>. From then on everything that comes into being there belongs to the group of the folder. You met this bit in the chapter on permissions, and here is the place where it earns its living.</p>
<p>And do not be surprised if somebody whom you have just put in the group still stands before a closed door. The groups are written on the badge when somebody signs in. Whoever is already in the building is still walking about with the old one. They have to go out once and come in again.</p>
<h3>Before you delete</h3>
<p><code>userdel -r</code> takes the home folder with it, and it does not ask. Perhaps there is something in there that others still need. In most companies people therefore do it in two steps. First lock the account and wait for a few weeks. Then look for what still belongs to it, with <code>sudo find / -xdev -user dev1</code>, and hand it over to somebody. Only then delete. Deleting is quick. Getting something back is not.</p>
''', kw=['useradd', 'useradd -m', 'adduser', 'usermod -aG', 'add user to group', 'groupadd', 'passwd', 'chpasswd', 'chage', 'password ageing', 'userdel -r', 'lock account', '/etc/skel'])

K.lesson('sudo', 'sudo, su and the sudoers file', f'''
<h3>The key to the machine room</h3>
<p>In the building there is a machine room with the main switch. The managing director could give everybody a key. Or she could sit in there herself all day. Both are bad. In most buildings there is therefore a book. Whoever wants to go in shows their own badge, their name is entered in the book, they do what they have to do, and come out again.</p>
<p><code>root</code> is the machine room. <code>sudo</code> is the book with the badge.</p>
{table(['Command', 'What happens', 'Password asked'], [
    ['<code>sudo CMD</code>', 'run one command as root, and log it', 'your own password, then remembered for 15 minutes by default'],
    ['<code>sudo -u NAME CMD</code>', 'run one command as another user', 'your own'],
    ['<code>sudo -i</code>', 'a full root login shell, until you type exit', 'your own'],
    ['<code>sudo -l</code>', 'list what you are allowed to run', 'your own'],
    ['<code>su - NAME</code>', 'become another user with a login shell', 'the password of that user'],
    ['<code>sudo visudo</code>', 'edit /etc/sudoers safely, with a syntax check', 'your own']])}
<p>Please compare the last column. <code>su</code> asks for the password of the other person. So everybody who wants to become root would have to know the password of root. If one of them leaves the company, everybody has to learn a new one. <code>sudo</code> asks for your own. Nobody needs to know the password of root. On Ubuntu it does not even have one. If somebody leaves, you take them off the list, and that is all.</p>
<p>And every entry is in the book. Who, when, what. If somebody has deleted something at three in the morning, you will find out who it was.</p>
{shape('A sudoers rule', """who      hosts = (run as users:groups)  tags       commands
%sudo    ALL   = (ALL:ALL)                         ALL
dev1     ALL   = (root)               NOPASSWD:    /usr/bin/systemctl restart nginx""", note='A % in front of the name means a group. Put your own rules in a small file in /etc/sudoers.d and create it with sudo visudo -f /etc/sudoers.d/NAME.')}
<p>A rule reads like a sentence: who, on which computers, as whom, what. <code>%sudo ALL=(ALL:ALL) ALL</code> means: the members of the group sudo may, on all computers, as anybody, do everything. The second rule is the opposite: dev1 may do exactly one thing, restart nginx, and does not have to give a password for it.</p>
{run('Reading and checking sudo rules, run as root', """grep -E '^(Defaults|root|%sudo|@includedir)' /etc/sudoers
sudo -l -U learner
printf 'learner ALL=(root) NOPASSWD: /usr/bin/systemctl restart nginx\\n' > /tmp/web-restart
visudo -cf /tmp/web-restart
printf 'learner ALL=(root) NOPASSWD /usr/bin/systemctl\\n' > /tmp/broken
visudo -cf /tmp/broken
rm /tmp/web-restart /tmp/broken""", root=True, note='The %sudo rule is why members of the sudo group may run any command. secure_path is the PATH sudo uses, which includes the sbin folders where admin tools live. visudo -c checked one good file and found the missing colon after NOPASSWD in the other, pointing at the column.')}
<p><code>visudo</code> is not an editor of its own. It is a careful colleague who holds the file while you write in it, and who reads it before it is saved. In the box you see why. In the second rule a colon is missing. If this file were active, sudo would refuse to work, for everybody. You would then have a broken rule that only root can repair, and the way to root leads through sudo.</p>
{note('A sudoers file with a syntax error can stop sudo from working for everyone. Never edit it with a plain editor. visudo refuses to save a broken file.', 'warn')}
<p>The last box of this lesson shows where the book lies. It is worth reading it now and then without a reason. You then know what a normal day looks like, and only somebody who knows what is normal will notice what is not.</p>
{cmdtable([
    ('/var/log/auth.log (Debian, Ubuntu), /var/log/secure (RHEL)', 'Every sudo use, login and failed password', 'sudo grep sudo /var/log/auth.log | tail'),
    ('journalctl _COMM=sudo', 'The same entries from the systemd journal', 'journalctl _COMM=sudo --since today'),
    ('who, w', 'Who is logged in now, and what they run', 'w'),
    ('last, lastb', 'Past logins, and failed ones (lastb needs root)', 'last -n 5')])}
<h3>What is new in Ubuntu 26.04</h3>
<p>If you sit in front of a newer Ubuntu, sudo looks a little different. Since version 26.04 the default is sudo-rs, a new version written in the language Rust, in which a whole class of mistakes with the memory is not possible. In daily use you will hardly notice the difference. One thing you will notice: while you are typing the password, stars appear. For forty years nothing at all was to be seen there, and beginners thought that the keyboard was broken. The rules are still in <code>/etc/sudoers</code>, and you still edit them with visudo. A few rare functions, such as rules out of an LDAP directory, no longer exist in it. For those cases the old one is still there, under the name <code>sudo.ws</code>.</p>
<h3>A second example: the volunteers at the community radio</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A community radio station near Freiburg has a server for the live stream and eleven volunteers, who look after it in turn. At the beginning everybody signs in with the same account, <code>radio</code>, and all of them know the password. It hangs in the studio on a note.</p>
<p>One Sunday the stream has been switched off, and the configuration has been overwritten. In the log it says: <code>radio</code>. Everyone looks at everyone else. It is not about guilt. Somebody had made a mistake and did not know it themselves. But because nobody knows who it was, nobody can find out what they were trying to do, and a week later it happens again.</p>
<p>Lioba sets it up anew in one afternoon. Everybody gets an account of their own. There is a group <code>stream</code>, and the folder with the configuration belongs to it. One rule in <code>/etc/sudoers.d/stream</code>: the members of this group may restart the streaming service, and nothing else. Two people are in the group sudo, and one of the two is always reachable. The note in the studio goes into the shredder.</p>
<p>In spring something of this kind happens again. This time it says in the log: <code>tobias : COMMAND=/usr/bin/systemctl restart stream</code>, at 20.02. She calls him up. He had wanted to change the volume and had pressed the wrong key. Ten minutes later it has been explained, and he writes a sentence about it in the instructions. This is what the names are for.</p>
''', kw=['sudo', 'sudo -i', 'sudo -u', 'sudo -l', 'su', 'su -', 'sudoers', 'visudo', 'sudoers.d', 'NOPASSWD', '%sudo group', 'secure_path', 'auth.log', 'least privilege'])

K.lesson('practice', 'Practice: manage an account in the practice shell', f'''
<h3>Your turn</h3>
<p>In the practice shell you can create accounts and throw them away again, without harming anybody. Before each command think about which file it will change, and afterwards look with <code>getent</code> or <code>grep</code> to see whether you were right. If a command is not found, it is in <code>/usr/sbin</code>, and then you need <code>sudo</code> in front of it.</p>
{lab('Create, change and remove an account', [
    ('Create the user dev1 with a home folder and bash as the login shell.', 'sudo useradd -m -s /bin/bash dev1', [{'exists': '/home/dev1', 'type': 'd'}, {'has': ['/etc/passwd', 'dev1:x:1002:1002::/home/dev1:/bin/bash']}]),
    ('Print the passwd line of dev1 with getent.', 'getent passwd dev1', [{'out': '^dev1:x:1002:'}]),
    ('Create a group called web.', 'sudo groupadd web', [{'has': ['/etc/group', 'web:x:']}]),
    ('Add dev1 to the group web, keeping its other groups.', 'sudo usermod -aG web dev1', [{'has': ['/etc/group', 'web:x:1003:dev1']}]),
    ('Give dev1 a password with chpasswd.', 'echo "dev1:Garden.Tree.42" | sudo chpasswd', [{'cmd': 'chpasswd'}, {'has': ['/etc/shadow', 'dev1:$y$']}]),
    ('Show the password status of dev1.', 'sudo passwd -S dev1', [{'out': '^dev1 P '}]),
    ('Lock the password of dev1.', 'sudo usermod -L dev1', [{'has': ['/etc/shadow', 'dev1:!$y$']}]),
    ('List the groups of dev1.', 'groups dev1', [{'out': '^dev1 : dev1 web$'}]),
    ('Delete dev1 together with its home folder.', 'sudo userdel -r dev1', [{'gone': '/home/dev1'}])])}
''', kw=['useradd practice', 'usermod practice', 'account lab', 'chpasswd practice', 'userdel practice'])

K.lesson('levels', 'Accounts and privilege from school to research', f'''
<h3>Small keys</h3>
<p>The real progress in this area consists of making the big key superfluous step by step. Instead of &ldquo;may do everything&rdquo; there are finely divided rights. A web server needs to be able to open a door with a number below 1024, and in former times it had to be root for that. Today it is given this one ability, and nothing else. They are called capabilities. A service gets an account that exists only as long as it is running. A person gets the great power for one hour, after somebody has agreed to it, and after that it is gone by itself.</p>
<p>The idea behind it is called least privilege, and it is simple. Give everybody exactly what they need for their work, and no more. Not because you mistrust them, but because everybody makes mistakes, because laptops get stolen, and because an attacker who gets hold of a small key can open only a small door.</p>
{ladder(
    '<p>Each person has their own account and password. Only administrators may use sudo, and they use it for one command at a time. Accounts for people who left are locked or deleted.</p>',
    '<p>Give rights through groups, not through individual sudo rules, and keep each sudoers.d rule as narrow as possible, with full paths. Avoid NOPASSWD for broad commands. A rule such as <code>(root) /usr/bin/vim</code> gives full root, because vim can start a shell. Service accounts use /usr/sbin/nologin and no password. Expire contractor accounts with <code>chage -E</code>.</p>',
    '<p>The Name Service Switch (/etc/nsswitch.conf) lets getent and every program read accounts from files, LDAP or SSSD, so large sites manage users centrally. PAM (Pluggable Authentication Modules, /etc/pam.d) decides how a login is checked, with password rules, lockouts after failed tries, and two-factor modules. sudo can log full session input and output, and its rules can live in LDAP.</p>',
    '<p>Password hashing has moved from MD5 crypt to SHA-512 crypt to yescrypt, a memory-hard function, because GPUs made fast hashes cheap to attack. Research on privilege separation, such as the OpenSSH design that splits a small privileged monitor from an unprivileged worker, and on Linux capabilities, which divide root’s power into pieces like CAP_NET_BIND_SERVICE, aims to make UID 0 matter less.</p>')}
{scene('the intern with root', '<p>A startup gave every developer <code>ALL=(ALL) NOPASSWD: ALL</code> for convenience. A leaked laptop key let an attacker log in as one developer and become root at once. The fix moved rights into groups, replaced the blanket rule with narrow files such as <code>%deploy ALL=(root) /usr/bin/systemctl restart app</code>, turned on passwords for sudo, and sent auth.log to a central log server, where a failed sudo now raises an alert.</p>')}
<p>One trap is easily overlooked in this. If you allow somebody to start an editor as root, &ldquo;only for this one file&rdquo;, then in this editor they can open a shell, and then they are root. The same goes for <code>less</code>, for <code>find</code>, and for many others. A narrow rule with a powerful program in it is a wide one. So allow commands that do one thing, such as restarting a certain service, and for editing files take <code>sudoedit</code>, which was made for this.</p>
<h3>A wrong belief: I am the only one here, so I might as well be root all the time</h3>
<p>It would be convenient. No password, no &ldquo;Permission denied&rdquo;. But the refusal does not only protect you from others. It protects you from yourself. If you mistype as a normal user, it hits your own files. If you mistype as root, it hits the computer. And every program that you start has the same rights as you. A web page with a prepared picture then does not run with your small badge but with the key to the machine room. sudo is the short pause in which you can think again: do I really want this.</p>
<h3>What you should take with you</h3>
<ul><li>The kernel knows only numbers. The names stand in <code>/etc/passwd</code>, and the hashes in <code>/etc/shadow</code>.</li><li>0 is root, 1 to 999 are services, from 1000 on come people.</li><li>Groups always with <code>usermod -aG</code>. Without the a somebody loses all the others.</li><li>Locking closes only the password. Think of the SSH keys as well.</li><li>sudo asks for your own password and writes everything down. Change rules only with <code>visudo</code>.</li><li>Give each person their own account, and only as much power as the work requires.</li></ul>
<p>Something for today: look at which accounts on your computer can sign in at all: <code>getent passwd | grep -v nologin | grep -v false</code>. Count them. For every line ask yourself whether you know who or what it is. Then type <code>sudo -l</code> and read what you are allowed to do. Most people have never looked at that.</p>
''', kw=['least privilege', 'sudo shell escape', 'nologin', 'chage -E', 'nsswitch.conf', 'LDAP', 'SSSD', 'PAM', 'yescrypt', 'Linux capabilities', 'privilege separation'])

K.quiz('e', 'Which file lists the accounts and is readable by everyone?', ['/etc/shadow', '/etc/passwd', '/etc/sudoers', '/etc/users'], 1, 'Despite the name.', '/etc/passwd has no hashes any more.')
K.quiz('e', 'Which UID does root have?', ['1', '0', '1000', '65534'], 1, 'The first number.', 'UID 0 is root.')
K.quiz('e', 'Which command runs one command as root?', ['su', 'sudo', 'root', 'admin'], 1, 'Superuser do.', 'sudo CMD.')
K.quiz('e', 'Where are the password hashes kept?', ['/etc/passwd', '/etc/shadow', '/etc/group', '/home'], 1, 'Hidden.', 'Only root can read /etc/shadow.')
K.quiz('m', 'Which command adds dev1 to docker without removing other groups?', ['usermod -G docker dev1', 'usermod -aG docker dev1', 'groupadd docker dev1', 'useradd -G docker dev1'], 1, 'Append.', '-a keeps the existing groups.')
K.quiz('m', 'What does an x in the second field of /etc/passwd mean?', ['No password', 'The hash is in /etc/shadow', 'The account is locked', 'Root only'], 1, 'Look elsewhere.', 'x points to /etc/shadow.')
K.quiz('m', 'Which password does sudo ask for by default?', ['The root password', 'Your own password', 'No password', 'The group password'], 1, 'Yours.', 'sudo checks your own password.')
K.quiz('m', 'How should you edit /etc/sudoers?', ['nano /etc/sudoers', 'sudo visudo', 'echo >> /etc/sudoers', 'chmod 777 first'], 1, 'Checked editing.', 'visudo checks the syntax before saving.')
K.quiz('m', 'passwd -S prints <code>dev1 L ...</code>. What does L mean?', ['Logged in', 'Locked password', 'Local account', 'Long password'], 1, 'Locked.', 'L is locked, P has a password, NP none.')
K.quiz('m', 'What does a % in front of a name in sudoers mean?', ['A comment', 'A group', 'A percentage', 'A host'], 1, 'Many users.', '%sudo means the group sudo.')
K.quiz('h', 'Why is <code>dev1 ALL=(root) /usr/bin/vim</code> dangerous?', ['vim is slow', 'vim can start a shell, which then runs as root', 'vim cannot read files', 'It is not dangerous'], 1, 'Escapes.', ':!bash inside vim gives a root shell.')
K.quiz('h', 'Which shell stops anyone logging in to a service account?', ['/bin/bash', '/usr/sbin/nologin', '/bin/sh', '/etc/shells'], 1, 'No login.', 'nologin prints a message and exits.')
K.quiz('h', 'A user was added to a group, but id in their open terminal does not show it. Why?', ['usermod failed', 'Group lists are read at login, so they must log in again', 'Groups need a reboot', 'id is cached for a day'], 1, 'Next login.', 'Log out and in, or run newgrp.')
K.quiz('x', 'Which file decides whether getent reads accounts from files or LDAP?', ['/etc/pam.d/common-auth', '/etc/nsswitch.conf', '/etc/login.defs', '/etc/sudoers'], 1, 'Name service.', 'nsswitch.conf lists the sources.')

K.calc('e', 'How many colon-separated fields does a line of /etc/passwd have?', '7', 'Count them.', ['name, password, UID, GID', 'comment, home, shell', eq('4 + 3 = 7')], check=7)
K.calc('e', 'Debian gives people UIDs from 1000. Accounts 1000, 1001 and 1002 exist. Which UID does useradd pick next?', '1003', 'One more than the highest.', ['The highest UID in the range is 1002.', 'useradd takes the next free number.', eq('1002 + 1 = 1003')], check=1003)
K.calc('m', 'A password was last changed on shadow day 20780, with a maximum age of 90. On which shadow day does it expire?', '20870', 'Add the days.', ['Expiry is last change plus maximum age.', '20780 + 90.', eq('20870')], check=20870)
K.calc('m', 'sudo remembers your password for 15 minutes by default. You ran sudo at 10:00 and again at 10:09. Until what minute past 10 is it remembered now?', '24', 'Each use restarts the timer.', ['The timer restarts at 10:09.', '9 + 15.', eq('10:24')], check=24)
K.calc('h', '/etc/shadow has mode 640, owner root, group shadow. How many of the classes owner, group and others may read it?', '2', '6 and 4 can read.', ['Owner 6 is rw, group 4 is r.', 'Others 0 is nothing.', eq('2 classes')], check=2)
K.calc('h', 'A shadow line has 9 fields and a passwd line 7. How many fields do the two lines of one account have together?', '16', 'Add them.', ['passwd has 7.', 'shadow has 9.', eq('7 + 9 = 16')], check=16)

K.must('Account files', '/etc/passwd (7 fields, readable), /etc/shadow (hashes and ageing, root only), /etc/group. getent reads them.')
K.must('UIDs', '0 is root, 1 to 999 system accounts, 1000 and up people. The kernel checks numbers, not names.')
K.must('Managing users', 'useradd -m -s /bin/bash, passwd or chpasswd, usermod -aG (never -G alone), chage, userdel -r.')
K.must('sudo', 'sudo CMD, sudo -i, sudo -u NAME, sudo -l. Edit rules only with visudo, keep them narrow in /etc/sudoers.d.')
K.must('Logs', 'sudo and logins go to /var/log/auth.log on Debian and Ubuntu, /var/log/secure on RHEL, and to the journal.')

T = K.topic(
    slug='users-sudo', topic='users-sudo',
    step=(1, 'Users and software', 'lx-admin-1', 'Manage accounts, groups and sudo rights, and install, update and remove software with package managers.', 'Intermediate'),
    title='Users, groups and sudo', short='Users and sudo', badge='1.1', minutes=50, added='2026-11-23',
    lead='Read the account files field by field, create, change and remove users and groups, set and lock passwords, and give exactly the right amount of root power with sudo and visudo.',
    desc='/etc/passwd, /etc/shadow and /etc/group with every field, UID ranges and /etc/login.defs, getent and id, useradd, adduser, usermod -aG, groupadd, passwd, chpasswd, chage and userdel, sudo, sudo -i, sudo -u, sudo -l and su, sudoers rules, visudo and /etc/sudoers.d, secure_path, and the auth log.',
    summary='Account files, managing users and groups, passwords and ageing, sudo and sudoers.',
    keywords=['useradd', 'usermod', 'userdel', 'groupadd', 'passwd', 'shadow', 'sudo', 'sudoers', 'visudo', 'getent', 'UID', 'GID'],
    recap='<p>Accounts live in /etc/passwd, /etc/shadow and /etc/group, and the kernel only sees UIDs and GIDs. useradd, usermod -aG, passwd, chage and userdel manage them as root. sudo runs single commands as root, with narrow rules written through visudo and every use logged.</p>')
