# Foundations 3.1: users, groups and permissions. rwx on files and folders, ls -l mode string, octal and symbolic
# chmod, chown and chgrp, umask, setuid, setgid and the sticky bit, how the kernel decides. Sources: GNU coreutils
# manual (chmod, chown, chgrp, stat, File permissions chapter), chmod(1), umask(2), path_resolution(7),
# capabilities(7) (CAP_DAC_OVERRIDE), inode(7) (S_ISUID, S_ISGID, S_ISVTX), acl(5), US patent 4,135,240 (setuid).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('who', 'Users, groups and the ls -l mode string', f'''
<h3>The house on the lake</h3>
<p>Three siblings own a small house on a lake. The key to the boat shed is held by the eldest, because he looks after the boat. The two others may take the boat out, but they may not repaint it. And the neighbours may look at it from the jetty.</p>
<p>Three circles: the one to whom it belongs, those who belong to the family, and everybody else. And three things that one can do: look, change, use.</p>
<p>Linux makes exactly this division for every single file on the computer. It is one of the oldest ideas of Unix, because from the beginning many people worked on one big machine, and nobody was to be able to read the letters of the others.</p>
<p>The three circles are called user (the owner), group and others. The three things are called read, write and execute, abbreviated to <code>r</code>, <code>w</code> and <code>x</code>. Three times three makes nine switches. Each is on or off. That is the whole secret of this chapter.</p>
{run('Who am I, and who owns what', """id
ls -l notes.txt scripts/hello.sh
ls -ld logs
ls -l /etc/passwd /etc/shadow /usr/bin/passwd""", note='learner owns its files, and /etc/shadow, which holds the password hashes, can be read only by root and the shadow group. The s in /usr/bin/passwd is the setuid bit, explained later in this chapter.')}
<p>Take the line <code>-rw-r--r--</code> and cut it up like a cake. The first character is the kind: <code>-</code> for a file, <code>d</code> for a folder. Then come three pieces with three characters each. <code>rw-</code> for the owner: may read and write, but not run it. <code>r--</code> for the group: may only read. <code>r--</code> for everybody else: likewise.</p>
<p>Now look at <code>/etc/shadow</code>. The encrypted passwords are in it. <code>rw-r-----</code>: root may do everything, the group shadow may read, and for everybody else there are three dashes. Nothing at all. As an ordinary user you cannot even look at it.</p>
{fxs(fx('-rw-r--r--', 'the mode string', 'First character is the type (- file, d folder, l link). Then three groups of three: owner, group, others.', key=True),
     fx('r = 4, w = 2, x = 1', 'the numbers', 'Add the switches of one class to get one digit. rw- is 4 + 2 = 6.'),
     fx('644', 'the same mode in numbers', 'Owner rw (6), group r (4), others r (4). The usual mode of a text file.', key=True))}
<p>People often write the nine switches as three digits. This works because <code>r</code> counts 4, <code>w</code> counts 2 and <code>x</code> counts 1, and because every sum of these is different. 6 can only be 4 plus 2, so rw. 5 can only be 4 plus 1, so r and x. 7 is everything. With a little practice you will read <code>644</code> as quickly as a price tag.</p>
<p>A small calculation as an exercise. You want the owner to be able to read, write and run something, the group to be able to read and run it, and everybody else nothing at all. Owner: 4 plus 2 plus 1 is 7. Group: 4 plus 1 is 5. Others: 0. So the mode is <code>750</code>, and in letters <code>rwxr-x---</code>. Now the other way round: what does <code>640</code> mean. 6 is 4 plus 2, read and write. 4 is read. 0 is nothing. That is the file with the passwords from above. After about ten such calculations you will no longer calculate.</p>
{table(['Letter', 'On a file', 'On a folder'], [
    ['r', 'Read the content (cat, less, cp from it)', 'List the names inside (ls)'],
    ['w', 'Change the content', 'Create, delete and rename entries inside (needs x too)'],
    ['x', 'Run it as a program', 'Enter it (cd) and reach anything inside by name']])}
<p>With a folder the letters mean something slightly different, and here many people go wrong. <code>r</code> on a folder means: I may see the list of names. <code>x</code> means: I may go through the door. <code>w</code> means: I may enter names on the list or cross them out.</p>
{note('Deleting a file is a change to the folder, not to the file. So whether you may delete notes.txt depends on the w and x of its folder, not on the mode of notes.txt.', 'tip')}
<p>This note is one of the most surprising in the whole chapter. Whether you may delete a file is not decided by the file. It is decided by the folder in which it lies, because deleting means crossing out a name on its list. A file on which you may not write a single letter can be deleted if the folder belongs to you.</p>
''', kw=['owner', 'group', 'others', 'rwx', 'mode string', 'ls -l', 'id', 'octal permissions', '644', '755'])

K.lesson('decide', 'How the kernel decides', f'''
<h3>The doorman asks only one question</h3>
<p>Remember the house on the lake. A man comes to the boat shed. The rule on the door says: the owner may look, the family may look and use, everybody else may look. The man is the owner. Now he wants to use the boat, and he points out that as a member of the family he would be allowed to.</p>
<p>The doorman shakes his head. &ldquo;You are the owner. For you the first line applies. I do not read any further.&rdquo;</p>
<p>This sounds pig headed, and that is precisely how the kernel does it. It asks three questions in a fixed order, and as soon as one is answered with yes, it looks only at that line.</p>
{steps('The permission check', [
    'If you are root, reading and writing are allowed. Executing a file still needs at least one x bit somewhere in its mode.',
    'If you are the owner of the file, only the owner bits count, even if the group or others bits would give you more.',
    'Otherwise, if you are a member of the file’s group, only the group bits count.',
    'Otherwise the others bits count.',
    'To reach the file at all, you also need x on every folder in its path, from / down.'])}
<p>In everyday life this makes no difference, because the owner normally has the most rights anyway. But it explains a riddle that you will meet at some point: you are the owner of a file, the group may read it, you are in the group, and nevertheless you get &ldquo;Permission denied&rdquo;. You have taken away your own right, and the group does not help you.</p>
<p>The first step in the list shows the exception. root may read and write everything. For him no doorman stands at the door. This is why you work as an ordinary user and borrow the rights of root only for a moment.</p>
{play('lx-access')}
<p>In the animation you set who is coming, what they want to do, and how the switches stand. Watch which of the three pieces lights up. The others remain dark, even if they would say yes. First choose learner, the owner, with the mode <code>460</code> and the action write. The group could write, the owner cannot. Then you have the man in front of his own boat shed.</p>
{note('Because only one class is checked, a file with mode 604 (rw- --- r--) can be read by strangers but not by members of its group. Unusual, but legal.', 'tip')}
<h3>All the doors on the way</h3>
<p>Up to now it was only about the last door. But a file lies in a folder, and this in another. To get to a letter on the third floor you have to be let in at the front door, at the staircase and at the flat. If one of them is locked, it does not matter that the letter is lying open on the table.</p>
{run('Folders need x to enter', """mkdir vault
echo secret > vault/key.txt
chmod 600 vault
ls vault
cat vault/key.txt
cd vault
chmod 700 vault
cat vault/key.txt""", note='With r but no x, ls can read the names in the folder, but nothing inside can be opened and cd is refused. Putting x back fixes both.')}
<p>This experiment is worth every minute. The folder <code>vault</code> gets <code>600</code>, that is, reading and writing, but no <code>x</code>. <code>ls vault</code> works, the name appears. But the file cannot be opened, and <code>cd</code> is refused. You are standing at the window and can see that a letter is lying there. The door is locked. After <code>chmod 700</code> it opens.</p>
<p>There is a command that goes along the way for you: <code>namei -l</code> followed by the path. It writes one line for each folder on the way, with owner and mode, from the root down to the file. You read it from top to bottom and look for the first line in which your <code>x</code> is missing. This is quicker than typing <code>ls -ld</code> five times, and you cannot leave out a door.</p>
<p>When you get &ldquo;Permission denied&rdquo; and the file itself looks fine, go along the path and look at every folder. It is nearly always one of them that has no <code>x</code> for you.</p>
''', kw=['permission check', 'root', 'CAP_DAC_OVERRIDE', 'search permission', 'folder x bit', 'path resolution', 'Permission denied'])

K.lesson('chmod', 'Changing permissions: chmod, chown, chgrp', f'''
<h3>Moving the switches</h3>
<p>Now we take a screwdriver. The command is called <code>chmod</code>, from &ldquo;change mode&rdquo;. There are two languages for it, and both are used every day.</p>
<p>The first language is digits: <code>chmod 755 deploy.sh</code>. This sets all nine switches at once, regardless of how they stood before. It is a complete order.</p>
<p>The second is letters: <code>chmod u+x hello.sh</code>. This says: for the user (<code>u</code>) put on (<code>+</code>) execution (<code>x</code>). Everything else stays as it was. It is a small correction. <code>g</code> stands for the group, <code>o</code> for the others, <code>a</code> for all.</p>
{cmdtable([
    ('chmod 755 FILE', 'Set the whole mode with numbers', 'chmod 755 deploy.sh'),
    ('chmod u+x FILE', 'Add execute for the owner (u user, g group, o others, a all)', 'chmod u+x hello.sh'),
    ('chmod go-w FILE', 'Remove write from group and others', 'chmod go-w report.txt'),
    ('chmod u=rw,go= FILE', 'Set exactly, = with nothing after it removes everything', 'chmod u=rw,go= key.pem'),
    ('chmod -R g+rX DIR', 'Recursive. Capital X adds x only to folders and files that already have some x', 'chmod -R g+rX shared'),
    ('chown USER FILE', 'Change the owner (root only)', 'sudo chown asha report.txt'),
    ('chown USER:GROUP FILE', 'Change owner and group together', 'sudo chown www-data:www-data site'),
    ('chgrp GROUP FILE', 'Change the group, to one you belong to', 'chgrp sudo notes.txt')])}
<p>If you only want to change one thing, take the letters. If you want to be certain what it is afterwards, take the digits. With the letters there is one trap: <code>o</code> means &ldquo;others&rdquo; and not &ldquo;owner&rdquo;. The owner is <code>u</code>, for user.</p>
{play('lx-chmod')}
<p>Let the animation change a mode and watch how the nine lights go on and off and how the digits below follow. Give yourself small tasks: private for me alone, readable for everybody, runnable for all. Say the number before you look.</p>
{run('Making a script runnable', """ls -l scripts/hello.sh
./scripts/hello.sh
chmod u+x scripts/hello.sh
ls -l scripts/hello.sh
./scripts/hello.sh Asha
chmod 600 notes.txt
chmod go-rx logs
ls -l notes.txt
ls -ld logs""", note='Permission denied until the owner gets x. After chmod the file shows rwx and runs.')}
<p>Here is a story that you will experience yourself soon. You write a script, call it, and the answer is &ldquo;Permission denied&rdquo;. Yet it is your own file. The switch <code>x</code> is missing. Linux does not simply run something because it looks like a program. Somebody must have said beforehand: yes, this may be run. One <code>chmod u+x</code>, and it greets Asha.</p>
<p>This is a protection. A file that you have downloaded from the internet does not have the <code>x</code>. It cannot start by accident. You have to want it.</p>
{run('Owners change only with root', """touch report.txt
chown root report.txt
chgrp sudo report.txt
ls -l report.txt""", note='A normal user may not give a file away, so chown fails. chgrp works because learner is a member of the group sudo and owns the file.')}
<p>You may not give away a file, not even your own. This looks strange. Why should you not be allowed to make a present of something? On large computers each user has a limit for their disk space. If presents were allowed, you could write &ldquo;belongs to Asha&rdquo; on your ten thousand holiday photos, and Asha&rsquo;s space would be full. So <code>chown</code> is reserved for root. The group, however, you may change, to one that you belong to yourself.</p>
{run('As root', """touch /home/learner/report.txt
chown root:root /home/learner/report.txt
ls -l /home/learner/report.txt
stat -c '%a %A %U:%G %n' /home/learner/report.txt""", root=True, keep=True, note='The prompt ends in # because this box runs as root. stat -c prints chosen fields: %a the mode in numbers, %A as letters, %U and %G the owner and group names.')}
<p>With whole trees of folders there is a pitfall. <code>chmod -R 644 photos</code> goes through everything and gives the folders 644 as well. Then they lack the <code>x</code>, and nobody can get in any more, not even you. For this case there is the capital X: <code>chmod -R u=rwX,go=rX photos</code>. It gives the <code>x</code> only to folders, and to files that already had one. So the photographs become readable but not runnable, and the doors stay open.</p>
{table(['Mode', 'Letters', 'Typical use'], [
    ['644', 'rw-r--r--', 'Ordinary files, web pages, configuration that is not secret'],
    ['600', 'rw-------', 'Secrets: SSH private keys, files with passwords'],
    ['755', 'rwxr-xr-x', 'Programs and scripts, ordinary folders'],
    ['700', 'rwx------', 'Private folders such as ~/.ssh'],
    ['750', 'rwxr-x---', 'Folders shared with one team'],
    ['777', 'rwxrwxrwx', 'Almost never right: anyone may change or replace it']])}
<p>These six numbers cover almost everything. Two of them are really worth knowing by heart: <code>644</code> for files and <code>755</code> for folders and programs. And with keys and passwords the rule is <code>600</code>, just for me.</p>
{note('chmod 777 to make an error go away is a classic mistake. It lets every user and every hacked service on the machine change the file. Find which user needs access and give only that.', 'warn')}
<p>The last row is a warning. <code>777</code> is the answer that you find most often in forums when something does not work. It does work afterwards. It is as if somebody complained that the key sticks, and you took the door off its hinges. Everybody on the computer may now change this file, including a program that somebody has broken into. If it does not work, ask who needs the right, and give it to them.</p>
''', kw=['chmod', 'chmod numeric', 'chmod symbolic', 'u+x', 'go-w', 'chmod -R', 'capital X', 'chown', 'chgrp', '777', '600'])

K.lesson('special', 'umask and the special bits', f'''
<h3>What new files are born with</h3>
<p>If you create a new file, it already has a mode. <code>644</code> usually. Nobody has typed that. Where does it come from.</p>
<p>Think of a stencil. A program that creates a file asks for everything that makes sense: <code>666</code> for files, <code>777</code> for folders. In front of this lies a stencil with holes, and what it covers does not get through. This stencil is called umask. With <code>022</code> it covers the 2, the writing, for the group and the others. From <code>666</code> this leaves <code>644</code>. From <code>777</code> it leaves <code>755</code>.</p>
{run('umask in action', """umask
touch a.txt
mkdir d1
umask 077
touch b.txt
mkdir d2
ls -ld a.txt d1 b.txt d2""", note='The umask change lasts only for this shell. Put umask 077 in ~/.bashrc to keep it.')}
<p>First the usual stencil, then a stricter one. With <code>077</code> everything is covered for the group and the others. The new file has <code>600</code>, the new folder <code>700</code>. On a computer that you share with others, this is a good setting for private things. It applies only to the window in which you typed it, unless you enter it in your settings file.</p>
{fxs(fx('mode = request AND NOT umask', 'umask removes bits', '666 with umask 022 gives 644. 777 with umask 077 gives 700.', key=True),
     fx('4000 setuid', 'run as the file owner', '/usr/bin/passwd is rwsr-xr-x and owned by root, so it can write /etc/shadow for you.'),
     fx('2000 setgid', 'group of the file or folder', 'On a folder, new files inherit the folder’s group. Perfect for team folders.'),
     fx('1000 sticky', 'only owners delete', '/tmp is drwxrwxrwt: everyone may create files, but only the owner of a file may delete or rename it.'))}
<h3>Three rare switches</h3>
<p>There is a fourth digit in front of the three, and you will see it now and then. It holds three special switches, and each solves a very concrete problem.</p>
<p>Setuid. You want to change your password. It is in <code>/etc/shadow</code>, and you may not write there. Nevertheless the command <code>passwd</code> works. The program carries an <code>s</code> in place of the <code>x</code>, and this means: whoever runs me does so with the rights of my owner, and that is root. It is like the clerk at the registry office. You may not write in the register yourself, but he may do it for you, and he only enters what is allowed. Dennis Ritchie invented this, and there was even a patent for it.</p>
<p>Setgid on a folder. A team shares a folder. Without this switch every new file belongs to the group of the person who created it, and the others cannot get in. With it every new file inherits the group of the folder.</p>
<p>Sticky. Everybody may put things into <code>/tmp</code>. That means that everybody has the <code>w</code> on the folder. And you remember: whoever has the <code>w</code> on the folder may delete, including the things of others. The sticky bit adds: but only your own.</p>
{run('The special bits you meet every day', """ls -ld /tmp /usr/bin/passwd
mkdir team
chmod 2775 team
chmod +t team
ls -ld team
stat -c '%a %n' team /tmp""", note='In ls -l the special bits replace the x position: s for setuid or setgid, t for sticky. A capital S or T means the special bit is set but the x under it is not.')}
<p>Look for the <code>t</code> at the end of <code>/tmp</code> and for the <code>s</code> in <code>passwd</code>. You now know why they are there. With two glances you have understood something past which many people have looked for years.</p>
{note('Linux ignores setuid and setgid on scripts that start with #!. Only compiled programs can use them, because a script could be swapped or tricked between the moment the kernel reads it and the moment the interpreter does.', 'tip')}
{lab('Lock down and open up', [
    ('Make <code>scripts/hello.sh</code> executable for its owner.', 'chmod u+x scripts/hello.sh', [{'mode': ['scripts/hello.sh', '744']}]),
    ('Run it with the name Asha.', './scripts/hello.sh Asha', [{'out': 'Hello, Asha!'}]),
    ('Make <code>notes.txt</code> readable and writable only by you, with numbers.', 'chmod 600 notes.txt', [{'mode': ['notes.txt', '600']}]),
    ('Give <code>poem.txt</code> the mode rw-r----- using letters.', 'chmod u=rw,g=r,o= poem.txt', [{'cmd': r'^\s*chmod\s+[ugoa=+,rwx-]+\s+poem\.txt'}, {'mode': ['poem.txt', '640']}]),
    ('Set your umask to 077.', 'umask 077', [{'cmd': r'^\s*umask\s+0?077\s*$'}]),
    ('Make a folder <code>private</code> and check it is rwx------.', 'mkdir private', [{'mode': ['private', '700']}]),
    ('Make a folder <code>team</code> and give it mode 2770 (setgid plus rwx for owner and group).', 'mkdir team; chmod 2770 team', [{'mode': ['team', '2770']}]),
    ('Try to read <code>/home/asha/diary.txt</code> and see the kernel refuse.', 'cat /home/asha/diary.txt', [{'cmd': r'diary\.txt'}, {'out': 'Permission denied'}])])}
<h3>A second example: the choir folder</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Schaffhausen five people from a choir share a small server on which sheet music lies. Each has their own account. There is a folder <code>noten</code>, and it belongs to the group <code>chor</code>. Everything is set up neatly, and yet every few weeks somebody writes: &ldquo;I cannot change the new sheet, it says permission denied.&rdquo;</p>
<p>Livia looks at it. The folder has <code>775</code>, so the group may write. But the file that Andri put in yesterday belongs to <code>andri andri</code>, with <code>644</code>. The group of the file is not the choir. It is Andri&rsquo;s own.</p>
<p>There are two causes, and both are in this chapter. New files take the group of the person who creates them. And the umask <code>022</code> takes away writing from the group. She does two things. <code>chmod g+s noten</code>, so that everything new belongs to the choir. And for the five accounts a umask of <code>002</code>, which leaves writing to the group.</p>
<p>After that nobody writes any more. She had not given anybody more rights than were planned. She had only made sure that the plan also applied to files that do not yet exist.</p>
''', kw=['umask', '022', '077', 'setuid', 'setgid', 'sticky bit', '/tmp', 'passwd', 'S_ISUID', 'team folder', 'chmod 2775'])

K.lesson('levels', 'Permissions from school to research', f'''
<h3>Small keys instead of one big one</h3>
<p>A caretaker with one key for everything is practical, until he loses it. That is why large buildings today give out keys that open only certain doors. The electrician gets the cellar and the lift, but not the flats.</p>
<p>Linux has gone the same way. root used to be allowed to do everything or nothing. Today this power has been divided into about forty small pieces, which are called capabilities. A web server can be given the one piece &ldquo;may use port 80&rdquo;, and nothing else. If somebody breaks into it, they have the key to one single door in their hand.</p>
{ladder(
    '<p>Every file has an owner, a group and others, and for each of them read, write and execute switches. chmod changes the switches, chown changes the owner, and root can do almost anything. Keep secrets at 600 and never use 777.</p>',
    '<p>Unix discretionary access control stores 12 mode bits in the inode: 9 rwx bits plus setuid, setgid and sticky. Access is checked against the effective user and group IDs of the process, using exactly one class. umask filters the mode requested in open() and mkdir(). Directory x is search permission.</p>',
    '<p>Modern Linux splits root into about 40 capabilities (capabilities(7)), so a web server can get only CAP_NET_BIND_SERVICE to use port 80. POSIX ACLs (getfacl, setfacl, shown as a + after the mode) give rights to extra users and groups. Mandatory access control in SELinux and AppArmor adds rules that even the owner cannot override, and setuid binaries are a classic source of privilege escalation bugs, so distributions keep their number small.</p>',
    '<p>Research compares discretionary, mandatory and role based models (Bell and LaPadula 1973 for secrecy, Biba 1977 for integrity), studies capability systems such as Capsicum in FreeBSD, and measures how often real systems are misconfigured. Container isolation builds on these ideas with user namespaces, where uid 0 inside a container maps to an unprivileged user outside, a topic in the advanced section.</p>')}
{scene('the leaked key', '<p>A developer copies a cloud SSH key to a shared server and gets <code>WARNING: UNPROTECTED PRIVATE KEY FILE!</code> followed by a refusal to use the key. ssh is right: the file was 644, readable by every user on the machine. <code>chmod 600 ~/.ssh/id_ed25519</code> fixes it, and <code>chmod 700 ~/.ssh</code> protects the folder.</p>')}
<p>Sometimes the three circles are not enough. You want exactly one additional person to be able to read a file, without founding a group for it. For this there are access control lists, a guest list beside the three circles. With <code>setfacl</code> you put a name on it, and <code>getfacl</code> shows the list. In <code>ls -l</code> you recognise such files by a small <code>+</code> after the nine letters. If you see it, you know that the letters do not tell the whole truth, and that you must look at the list.</p>
<h3>A wrong belief: as root everything is easier</h3>
<p>It is. This is just what makes it dangerous. As an ordinary user a typing error hits your own files. As root it hits the whole computer, and nobody asks again. In addition, files that you create as root belong to root, and the next day you wonder why you cannot change them any more. Work as yourself, and put <code>sudo</code> only in front of the one command that needs it. The chapter on users in the administration part shows how this works.</p>
<h3>What you should take with you</h3>
<ul><li>Three circles: owner, group, others. Three rights: read, write, execute. Nine switches in all.</li><li>r is 4, w is 2, x is 1. <code>644</code> for files, <code>755</code> for programs and folders, <code>600</code> for secrets.</li><li>Only one circle counts, the first one that fits.</li><li>On a folder <code>x</code> means going through, and <code>w</code> means creating and deleting. Every folder on the way needs the <code>x</code>.</li><li><code>chmod 777</code> is never the solution. Ask who needs it, and give it to them.</li></ul>
<p>Something for today: go through your home folder with <code>ls -l</code> and translate the mode of five things into a sentence each, such as &ldquo;I may read and write, everybody else may only read&rdquo;. Then set one file so that nobody but you can read it, and check it with a second <code>ls -l</code>. After that the wall of letters is a language that you can read.</p>
''', kw=['capabilities', 'ACL', 'getfacl', 'setfacl', 'SELinux', 'AppArmor', 'MAC', 'DAC', 'privilege escalation', 'Bell LaPadula'])

K.quiz('e', 'In -rwxr-xr--, what may "others" do?', ['Read, write and execute', 'Read and execute', 'Read only', 'Nothing'], 2, 'Last three letters.', 'The last group r-- belongs to others: read only.')
K.quiz('e', 'What number stands for rw-?', ['4', '5', '6', '7'], 2, 'r 4 plus w 2.', '4 + 2 = 6.')
K.quiz('e', 'Which command makes deploy.sh runnable by its owner?', ['chmod u+x deploy.sh', 'chown x deploy.sh', 'run deploy.sh', 'chmod 444 deploy.sh'], 0, 'u plus x.', 'chmod u+x adds execute for the owner.')
K.quiz('e', 'What is the mode 755 in letters?', ['rwxr-xr-x', 'rwxrwxrwx', 'rw-r--r--', 'rwx------'], 0, '7 5 5.', '7 rwx, 5 r-x, 5 r-x.')
K.quiz('m', 'Which mode should an SSH private key have?', ['644', '600', '755', '777'], 1, 'Only you.', '600 lets only the owner read and write it, and ssh refuses keys others can read.')
K.quiz('m', 'A folder has r but not x for you. What happens?', ['You can cd into it', 'You can list names, but cannot enter it or open files inside', 'You can delete it', 'Nothing changes'], 1, 'x is search.', 'r lists names, x is needed to pass through.')
K.quiz('m', 'You may delete a file you do not own if ...', ['The file is 666', 'You have w and x on its folder and the folder is not sticky', 'You are in its group', 'Never'], 1, 'Deleting changes the folder.', 'Removing a name needs write and search permission on the folder.')
K.quiz('m', 'With umask 027, what mode does a new file get?', ['640', '750', '644', '600'], 0, '666 minus bits 027.', '666 with 027 removed is 640.')
K.quiz('m', 'Why does /usr/bin/passwd have an s in its mode?', ['It is a script', 'setuid: it runs as its owner root, so it can update /etc/shadow', 'It is sticky', 'It is a link'], 1, 'Set user ID.', 'setuid makes the program run with the owner’s rights.')
K.quiz('h', 'A file is ---rwx--- owned by you and in your group. Can you read it?', ['Yes, through the group bits', 'No, as owner only the owner bits count', 'Yes, always', 'Only with sudo'], 1, 'Only one class is checked.', 'The owner class is chosen first and its bits are all off.')
K.quiz('h', 'What does chmod -R g+rX shared do?', ['Adds read and execute to everything', 'Adds read to everything and execute only to folders and files that already have some x', 'Removes execute', 'Changes the owner'], 1, 'Capital X.', 'X adds search to folders without making every file executable.')
K.quiz('h', 'ls -ld team shows drwxrws---. What does the s mean?', ['setuid', 'setgid: new files inside get the folder’s group', 'sticky', 'socket'], 1, 's in the group position.', 's in the group x position is the setgid bit.')
K.quiz('x', 'Which kernel feature lets a program bind port 80 without being fully root?', ['setgid', 'The capability CAP_NET_BIND_SERVICE', 'umask', 'The sticky bit'], 1, 'Root split into pieces.', 'capabilities(7) divides root privileges into units.')

K.calc('e', 'What is the octal digit for r-x?', '5', 'Add the values.', ['r = 4.', 'x = 1.', eq('4 + 1 = 5')], check=5)
K.calc('e', 'Write rwxr-x--- as a three digit number.', '750', 'One digit per class.', ['rwx = 4 + 2 + 1 = 7.', 'r-x = 4 + 1 = 5.', '--- = 0.', eq('750')], check=750)
K.calc('m', 'A new folder is made with umask 027. What mode does it get?', '750', 'Folders start from 777.', ['Start: 777 (rwxrwxrwx).', 'Remove 027: group loses w, others lose rwx.', eq('777 with 027 removed = 750')], check=750)
K.calc('m', 'A file has mode 640. You run chmod g+w,o+r. What is the new mode as a number?', '664', 'Add the bits.', ['Group: 4 + 2 = 6.', 'Others: 0 + 4 = 4.', eq('6 6 4, so 664')], check=664)
K.calc('m', 'How many different nine bit permission patterns (rwx for three classes) are possible?', '512', 'Each bit is on or off.', ['9 bits.', 'Each has 2 states.', eq('2⁹ = 512')], check=512)
K.calc('h', 'Write the full four digit mode of /tmp, which ls shows as drwxrwxrwt.', '1777', 'The t is the sticky bit.', ['rwx rwx rwx = 777.', 't in the last place means sticky, value 1000, with x set.', eq('1000 + 777 = 1777')], check=1777)

K.must('Mode string', 'Type, then owner, group and others, each rwx. r 4, w 2, x 1. 644 files, 755 programs and folders, 600 secrets.')
K.must('One class', 'The kernel uses only the first class that matches: root, owner, group, others. You also need x on every folder in the path.')
K.must('chmod', 'Numbers set everything (chmod 750). Letters change parts (u+x, go-w, u=rw). -R for trees, X for folders only.')
K.must('Ownership', 'chown needs root. chgrp works for groups you belong to. Deleting needs w and x on the folder.')
K.must('umask and special bits', 'umask removes bits from new files (022 gives 644 and 755). setuid 4000, setgid 2000, sticky 1000 as on /tmp.')

T = K.topic(
    slug='permissions', topic='permissions',
    step=(3, 'Permissions and editing', 'lx-basics-3', 'Who may read, change or run each file, and how to edit text in the terminal with nano and vim.', 'Beginner'),
    title='Users, groups and permissions', short='Permissions', badge='3.1', minutes=40, added='2026-11-23',
    lead='Read the nine letters of ls -l, understand exactly how the kernel decides who may open a file, change permissions and owners safely, and meet umask, setuid, setgid and the sticky bit.',
    desc='Owner, group and others, rwx on files and folders, octal and symbolic modes, the kernel permission check, chmod, chown and chgrp, umask, setuid on passwd, setgid team folders, the sticky bit on /tmp, capabilities, ACLs and mandatory access control.',
    summary='rwx, 644 and 755, chmod, chown, umask, setuid, setgid and the sticky bit.',
    keywords=['permissions', 'chmod', 'chown', 'chgrp', 'umask', 'rwx', 'octal', 'setuid', 'setgid', 'sticky bit', 'Permission denied'],
    recap='<p>Owner, group, others, each rwx. The kernel checks one class. chmod with numbers or letters, chown as root, umask for new files, and the special bits s and t.</p>')
