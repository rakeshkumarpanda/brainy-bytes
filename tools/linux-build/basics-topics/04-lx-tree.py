# Foundations 2.1: the single file tree, the Filesystem Hierarchy Standard, absolute and relative paths, . .. ~ and -,
# pwd, cd and ls in depth, hidden files. Sources: Filesystem Hierarchy Standard 3.0 (Linux Foundation, 2015),
# file-hierarchy(7) from systemd, GNU coreutils ls documentation, bash(1) on cd and tilde expansion, the Debian
# usrmerge notes (/bin, /sbin and /lib as links into /usr).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('onetree', 'One tree for everything', f'''
<h3>One river with many streams</h3>
<p>On a map you can put your finger on any little stream in a river basin and follow it downwards. It flows into a larger one, that one into an even larger one, and in the end you always arrive at the same place. It does not matter where you began. There is one river.</p>
<p>On Linux it is the same with files, only seen from the other direction. There is one beginning, and from there it branches out into everything that exists on the computer. This beginning is called the root, and it is written as a single slash: <code>/</code>.</p>
<p>On Windows it is different. There each disk gets a letter of its own, C, D, E, and each letter is a separate little world. If you plug in a stick, a new world appears. With Linux no new world appears. The stick is attached somewhere as a branch, for example at <code>/media/learner/USB</code>. If you go into this folder, you are on the stick, without having noticed the crossing. This attaching is called mounting.</p>
{sample('The top of the tree on a typical Ubuntu machine', 'ls /', 'bin   dev  home  lib64  mnt  proc  run   srv  tmp  var\nboot  etc  lib   media  opt  root  sbin  sys  usr', note='Your list may have a few more names, such as snap or lost+found. The build machine of this page is a container with extra folders, so this is a typical desktop listing.')}
<p>This has a practical consequence that is worth a lot in companies. A program that writes to <code>/var/lib/shop</code> does not need to know on which disk that is. If the disk becomes too small, somebody attaches a bigger one at the same place, and the program notices nothing. It knows only the path and not the device.</p>
<p>Upper and lower case letters are different too. <code>Notes.txt</code> and <code>notes.txt</code> are two files, and they can lie side by side in the same folder. On Windows and on most Macs they would be the same one. If you come from there, this is the most common stumbling block in the first week. Many people therefore make it a rule for themselves to write all names in small letters.</p>
<p>Two small words about language. What is called a folder on Windows is usually called a directory on Linux. It is the same thing, and in this course both words are used. And between the names there is always a slash that leans to the right, <code>/</code>. The other one, <code>\\</code>, is used on Windows and means something quite different on Linux.</p>
{play('lx-path')}
<p>The animation shows a small tree. On the left you say where you are standing, on the right you give a path, and then you can watch how the way is walked, name by name. Take the suggestion <code>../learner/logs/app.log</code> first. Then change the path to <code>logs/missing.txt</code> and look at which point it stops. The kernel does not look for the file &ldquo;somewhere&rdquo;. It goes from door to door, and at the first door that does not exist it turns round.</p>
{note('The word root means two different things. / is the root directory, the top of the tree. root is also the name of the administrator user, whose home folder is /root. Context tells you which one is meant.', 'warn')}
''', kw=['root directory', 'slash', 'single tree', 'directory', 'folder', 'mount', 'drive letters'])

K.lesson('fhs', 'What lives where: the standard folders', f'''
<h3>Where the spoons are</h3>
<p>If you help in the kitchen of friends, you open the first drawer and there is the cutlery. The bin is under the sink. The salt is beside the stove. You have never been in this kitchen, and still you find almost everything, because people put things in similar places.</p>
<p>On Linux this has even been written down. There is a document called the Filesystem Hierarchy Standard, and it says what belongs in which folder. This is why somebody who has never seen a certain server finds the logs on it in ten seconds.</p>
{table(['Folder', 'What it holds', 'Example'], [
    ['/', 'The root, the top of everything', ''],
    ['/home', 'One folder per person for their own files', '/home/learner/notes.txt'],
    ['/root', 'Home folder of the root user', ''],
    ['/etc', 'System wide settings, as plain text files', '/etc/hostname, /etc/passwd'],
    ['/usr/bin', 'Programs for everyone. /bin is now a link to it on most distributions', '/usr/bin/ls'],
    ['/usr/sbin', 'Programs for system administration', '/usr/sbin/useradd'],
    ['/usr/lib, /lib', 'Libraries the programs share', 'libc.so.6'],
    ['/usr/local', 'Software you install yourself, outside the package manager', '/usr/local/bin/mytool'],
    ['/opt', 'Big add-on packages from outside companies', '/opt/google/chrome'],
    ['/var', 'Data that changes while the system runs', '/var/log/syslog, /var/www'],
    ['/var/log', 'Log files', '/var/log/auth.log'],
    ['/tmp', 'Temporary files, often wiped at reboot, writable by everyone', ''],
    ['/boot', 'The kernel and the files needed to start the computer', '/boot/vmlinuz'],
    ['/dev', 'Device files: disks, terminals, /dev/null', '/dev/sda'],
    ['/proc and /sys', 'Pretend files made by the kernel that show live information', '/proc/cpuinfo'],
    ['/mnt and /media', 'Places to attach other disks, by hand or automatically', '/media/learner/USB'],
    ['/run', 'Runtime data since the last boot, such as process id files', '/run/sshd.pid'],
    ['/srv', 'Data served by this machine, for example a website', '/srv/www']])}
<p>That is a long list, and you do not have to learn it by heart. Begin with five and give each a sentence.</p>
<ul><li><code>/home</code>: this is where people live. Each has a room of their own.</li><li><code>/etc</code>: here are the settings, almost all of them as readable text.</li><li><code>/var/log</code>: this is the diary. Whatever happens on the computer is written down here.</li><li><code>/usr/bin</code>: here are the tools, that is, the programs.</li><li><code>/tmp</code>: this is the side table. Anybody may put something down, and nobody should rely on it still being there tomorrow.</li></ul>
<p>With these five you can answer most questions already. A program behaves strangely: look in <code>/etc</code>. Something broke in the night: look in <code>/var/log</code>. The name <code>var</code>, by the way, stands for variable, for things that change all the time. And <code>etc</code> really does come from &ldquo;et cetera&rdquo;. In the early days of Unix everything that belonged nowhere else ended up there.</p>
<p>Three more folders deserve a sentence, because you will soon meet them. <code>/dev</code> contains the devices, so a whole disk appears there as something like a file. <code>/proc</code> and <code>/sys</code> are the kernel&rsquo;s windows, through which you can look inside while it is working. And <code>/usr/local</code> is for what you have installed yourself, past the package tool. This last one is an agreement that saves trouble: the system never puts anything there, and so an update never overwrites what is yours.</p>
{run('Look at some of them for real', '''ls -ld /bin /sbin /lib
ls /etc | head -n 5
cat /etc/hostname
head -n 2 /proc/cpuinfo''', note='On Ubuntu 24.04, /bin, /sbin and /lib are symbolic links into /usr (the "merged /usr" layout). /proc/cpuinfo is not on any disk: the kernel writes it when you read it.')}
<p>Look at the first block. In front of the names there is an <code>l</code>, and behind them an arrow. <code>/bin</code> is not a real folder any more. It is a signpost to <code>/usr/bin</code>. How that came about is a nice story, and it is told in the box below.</p>
<p>And look at the last command. <code>/proc/cpuinfo</code> looks like a file. You can read it like a file. But it is on no disk. When you open it, the kernel quickly writes down what it knows about the processor at this moment. It is as if you were asking a porter a question through a letter box, and a freshly written note came out. In Linux very many things look like files that are not files, and this makes life easier, because you need only one kind of tool for all of them.</p>
{note('A quick memory aid: /etc for settings, /var for things that vary, /usr for installed programs, /home for people, /tmp for throw away files, /dev for devices.', 'tip')}
{deep('Why /bin and /usr/bin both exist', '<p>In early Unix the first disk was small, so the programs needed to start the system lived in /bin and everything else went on a second disk mounted at /usr. That reason disappeared long ago. Fedora (2012), Debian 12 (2023) and Ubuntu now keep everything in /usr and make /bin, /sbin and /lib links to it, so old scripts that call /bin/sh still work.</p>')}
''', kw=['FHS', 'Filesystem Hierarchy Standard', '/etc', '/home', '/var', '/usr', '/bin', '/tmp', '/dev', '/proc', '/opt', 'usrmerge'])

K.lesson('paths', 'Absolute and relative paths, . .. and ~', f'''
<h3>The postal address and the neighbour&rsquo;s directions</h3>
<p>You can tell somebody the way to a house in two ways. The first is the full address: Poland, Lublin, Lipowa Street 14, second floor. With it a letter arrives from anywhere in the world. The second is what you say to a neighbour: &ldquo;Two houses further, on the left.&rdquo; That is shorter. But it is right only if the neighbour is standing where you are standing.</p>
<p>Paths come in the same two kinds. An absolute path begins with a slash, and it tells the whole way from the root onwards. It is right everywhere. A relative path does not begin with a slash, and it tells the way from where you are at the moment.</p>
{fxs(fx('Absolute path', 'starts with <code>/</code>', 'The full route from the root. It means the same thing wherever you are: /home/learner/logs/app.log.', key=True),
     fx('Relative path', 'does not start with <code>/</code>', 'A route from the folder you are in now. From /home/learner, logs/app.log means /home/learner/logs/app.log.', key=True),
     fx('Special names', '<code>.</code> this folder, <code>..</code> the parent, <code>~</code> your home, <code>-</code> the previous folder (only for cd)', 'They can be mixed into any path: ../asha, ~/logs, ./script.sh.'))}
<p>This one character at the beginning decides everything. <code>logs/app.log</code> and <code>/logs/app.log</code> look almost the same. The first looks for the folder logs in the folder in which you are standing. The second looks for a folder logs right at the top, at the root, and there is none. A great many messages with &ldquo;No such file or directory&rdquo; come from one slash too many or too few.</p>
<p>Then there are four abbreviations. <code>.</code> means here. <code>..</code> means one level up. <code>~</code> means my home. And <code>-</code> means, only with <code>cd</code>, back to where I just was.</p>
<p>The wave has a pretty origin. In 1976 there was a popular terminal called ADM-3A. On its keyboard the key for Home and the character <code>~</code> were on the same key. People who worked with it at the University of California in Berkeley therefore used <code>~</code> for the home folder. The terminal has long since disappeared. The habit has remained.</p>
{steps('Work out where logs/../scripts/./hello.sh points, starting in /home/learner', [
    'Start: /home/learner (the path does not start with /, so it is relative).',
    'logs: go into /home/learner/logs.',
    '..: go up to the parent, back to /home/learner.',
    'scripts: go into /home/learner/scripts.',
    '.: stay where you are.',
    eq('hello.sh: the file /home/learner/scripts/hello.sh')])}
<p>Do this example once with your finger on the tree of the animation. The path looks senseless, first in, then out again. But such paths arise all the time when programs put them together from pieces. It is important only that you can work them out calmly, one name after another.</p>
{run('Paths in action', '''pwd
cd logs
pwd
cd ..
pwd
cd /etc
pwd
cd ~
pwd
cd -
cd
pwd''', note='cd - goes back to the previous folder and prints it. cd with nothing goes home.')}
<p>Follow the answers with your eyes. After <code>cd logs</code> you are one level deeper. After <code>cd ..</code> you are back. <code>cd /etc</code> jumps right across the tree, because it is an absolute path. <code>cd ~</code> brings you home. And <code>cd -</code> is the button &ldquo;back to the last channel&rdquo; on the remote control. If you have to go back and forth between two folders, it saves you a lot of typing.</p>
<p>And <code>cd</code> quite by itself brings you home, from wherever you are. If you ever feel lost, that is the way out.</p>
{note('Every folder contains . and .., even the root. In / the parent .. points back to / itself, so cd .. at the top stays at the top.', 'tip')}
<p>When should you take which one? When you are typing yourself and see where you are standing, take the relative one, because it is shorter. When you write something down that will be used later, by somebody else, or by the computer at night, take the absolute one. The neighbour&rsquo;s directions are for a conversation over the garden fence. For a letter you write the address.</p>
<h3>A second example: the backup that saved nothing</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zofia looks after the computers of a small museum of toys in Kielce. She writes a script that packs the folder with the photographs every night. She tries it out, it works, and she sets it up so that it starts by itself at two o&rsquo;clock.</p>
<p>After three weeks a disk breaks. She opens the backup, and it is empty. All twenty one of them are empty.</p>
<p>In her script it said <code>cp -r photos /backup</code>. When she tried it out, she was standing in <code>/home/zofia</code>, and there the folder photos was. At night the script was started by the system, and the system was standing somewhere else, in a different folder. There was no <code>photos</code> there. The way &ldquo;two houses further on the left&rdquo; was right, but the neighbour was standing in a different street.</p>
<p>The message about it had been written every night, in a log that nobody read.</p>
<p>Since then a rule has applied to her: in everything that runs by itself, only full addresses. <code>/home/zofia/photos</code> and not <code>photos</code>. It takes ten more keystrokes. And once a month she opens a backup and looks inside.</p>
''', kw=['absolute path', 'relative path', 'dot', 'dot dot', 'tilde', 'cd -', 'pwd', 'cd', 'parent directory'])

K.lesson('ls', 'Seeing what is there: ls in depth', f'''
<h3>Reading a label</h3>
<p>On a parcel there is a label: sender, weight, date, a number. If you do not know it, it is a jumble. If you work in the post room, one glance is enough: heavy, from Monday, goes to the third floor.</p>
<p><code>ls -l</code> prints such a label for every file. At first it looks like a wall of signs. After today it will be a table with seven columns.</p>
{run('Read a long listing', '''ls -l
ls -A
ls -F''')}
<p>Take the line with <code>notes.txt</code> and go from left to right. <code>-rw-r--r--</code> says what kind of thing it is and who may do what with it. A <code>-</code> at the beginning is an ordinary file, <code>d</code> is a folder, <code>l</code> is a signpost to something else. The nine characters after it are the permissions, to which a whole chapter is devoted. Then comes a small number, the number of names this thing has. Then twice <code>learner</code>: the first is the owner, the second the group. Then <code>46</code>, the size in bytes. Then the time of the last change. And at the very end the name.</p>
{table(['Column in ls -l', 'Example', 'Meaning'], [
    ['1. Type and permissions', '<code>drwxr-xr-x</code>', 'First letter: - file, d directory, l symbolic link, c and b devices. Then nine permission letters (chapter 3.1).'],
    ['2. Links', '<code>2</code>', 'How many names point to this item (chapter on inodes)'],
    ['3. Owner', '<code>learner</code>', 'The user who owns it'],
    ['4. Group', '<code>learner</code>', 'The group that owns it'],
    ['5. Size', '<code>332</code>', 'Bytes. A directory shows the space for its list of names, often 4096'],
    ['6. Time', '<code>Nov 23 09:30</code>', 'Last time the content was changed. Older than six months shows the year instead of the time'],
    ['7. Name', '<code>latest.log -&gt; logs/app.log</code>', 'For a link, also where it points']])}
<p>Now look at the line with <code>latest.log</code>. It begins with <code>l</code>, and behind the name stands an arrow. This is a signpost. The size is 12, and this is precisely the number of letters in <code>logs/app.log</code>. A signpost contains nothing but the address to which it points.</p>
{cmdtable([
    ('ls', 'Names in the current folder', 'ls'),
    ('ls -l', 'Long listing: type and permissions, links, owner, group, size, time, name', 'ls -l logs'),
    ('ls -a', 'Also show hidden names, the ones starting with a dot, plus . and ..', 'ls -a'),
    ('ls -A', 'Hidden names too, but without . and ..', 'ls -A'),
    ('ls -h', 'With -l, sizes like 4.0K instead of 4096', 'ls -lh'),
    ('ls -t', 'Newest first. Add -r to reverse any order', 'ls -ltr'),
    ('ls -S', 'Biggest first', 'ls -lS'),
    ('ls -R', 'Go into every subfolder too', 'ls -R projects'),
    ('ls -d', 'Show the folder itself, not its contents', 'ls -ld /tmp'),
    ('ls -F', 'Add a mark: / for folders, * for programs, @ for links', 'ls -F')])}
<p>Of these many options three are worth learning by heart, as one word: <code>ls -ltr</code>. It means long, sorted by time, reversed. The newest file is then at the very bottom, directly above your prompt. After every program that writes something you can see at a glance what it was. Many people type this fifty times a day.</p>
<p>A word about the sizes as well. <code>4096</code> beside a folder does not mean that its contents are 4096 bytes in size. It is the size of the list of names that the folder contains, one block on the disk. A folder with ten films in it also shows 4096. If you want to know how much lies in a folder altogether, there is a separate command, <code>du</code>, which you will meet later. The label on the box only tells you how big the box is.</p>
<p>And then there are the hidden files. If a name begins with a dot, <code>ls</code> does not show it. This came about by accident. In the first Unix the author wanted to leave out the entries <code>.</code> and <code>..</code>, and for the sake of simplicity he left out everything that begins with a dot. People noticed this and began to put their settings into files with a dot in front, so that they are not in the way. A small carelessness has become a custom. With <code>ls -a</code> you see them all.</p>
{note('Files whose names start with a dot are <b>hidden</b>. It is only a naming habit, not a security feature: ls -a shows them. Settings files like .bashrc are hidden so they do not clutter your home folder.', 'tip')}
{lab('Walk the tree', [
    ('Show the full path of where you are.', 'pwd', [{'out': '^/home/learner$'}]),
    ('Go into the <code>logs</code> folder.', 'cd logs', [{'cwd': '/home/learner/logs'}]),
    ('Go back up to the parent folder with <code>..</code>', 'cd ..', [{'cmd': r'cd\s+\.\.'}, {'cwd': '/home/learner'}]),
    ('Jump to <code>/etc</code> with an absolute path.', 'cd /etc', [{'cwd': '/etc'}]),
    ('List /etc in long form.', 'ls -l', [{'cmd': r'ls\s+-\w*l'}, {'out': 'passwd'}]),
    ('Go home with the tilde.', 'cd ~', [{'cwd': '/home/learner'}]),
    ('Show hidden files in your home folder.', 'ls -a', [{'cmd': r'ls\s+-\w*[aA]'}, {'out': r'\.bashrc'}]),
    ('List the scripts folder without going into it, using a relative path.', 'ls -l scripts', [{'cmd': r'ls\b.*scripts'}, {'out': 'hello.sh'}])])}
''', kw=['ls', 'ls -l', 'ls -a', 'hidden files', 'dotfiles', 'ls -lh', 'ls -ltr', 'ls -R', 'ls -d', 'long listing columns'])

K.lesson('levels', 'The file tree from school to research', f'''
<h3>The same plan in every town</h3>
<p>The Romans built many of their towns to the same plan. Two main streets that cross, the forum in the middle, the baths near it. A soldier who was transferred from one end of the empire to the other found his way in the new town on the first evening. He did not know the town. He knew the plan.</p>
<p>This is what you have learned in this chapter. You do not know every server. But you know where you have to look.</p>
{ladder(
    '<p>All the files in Linux live in one big upside down tree. The top is called root and written /. Folders hold files and other folders. A path is the list of folder names you walk through to reach a file.</p>',
    '<p>Linux presents a single hierarchical namespace rooted at /. Other filesystems are mounted onto directories. The FHS assigns roles to top level directories. Paths are absolute or relative to the process working directory, and the kernel resolves them component by component.</p>',
    '<p>Path resolution (namei) walks each component through the dentry cache, checks execute permission on every directory crossed, follows symbolic links (up to 40 in a path), and crosses mount points. Each process has its own current directory and root directory, which chroot and mount namespaces change, so two processes can see different trees.</p>',
    '<p>Current work includes per process views of the tree in containers (mount namespaces, overlay filesystems), safer path lookup with openat2() and its RESOLVE_ flags (Linux 5.6, 2020) against symlink race attacks, and union and network filesystems. Older research systems such as Plan 9 from Bell Labs pushed the one tree idea further, with every resource as a file in a per process namespace.</p>')}
{scene('a web server', '<p>On a Linux web server, the website files usually live in /var/www, the settings of the web server in /etc/nginx, its logs in /var/log/nginx, and the program itself in /usr/sbin/nginx. An engineer who has never seen that server can still find everything in a minute, because every machine follows the same layout.</p>')}
<p>There is one more reason why the common plan is valuable. Programs rely on it too. When you install something, the package tool puts the program into <code>/usr/bin</code>, the settings into <code>/etc</code>, the manual page into <code>/usr/share/man</code>, and the log goes to <code>/var/log</code>. Every piece lies where it belongs, and when you remove the program, the tool knows where to look. On systems without such a plan, every program puts its things wherever it wants. Anybody who has ever tried to remove such a program completely knows how that ends.</p>
<h3>A wrong belief: hidden files are secret files</h3>
<p>A dot at the beginning does not protect anything. Everyone who types <code>ls -a</code> sees the file, and everyone who has the right can read it. It is like a drawer without a label: people walk past it, but it is not locked. If something really has to be protected, you need the permissions, and they come in chapter 3.1.</p>
<h3>What you should take with you</h3>
<ul><li>There is one tree, and it begins at <code>/</code>. Disks and sticks are attached to it as branches.</li><li><code>/home</code> for people, <code>/etc</code> for settings, <code>/var/log</code> for the diary, <code>/usr/bin</code> for programs, <code>/tmp</code> for a short time.</li><li>A path with <code>/</code> in front is an address and is right everywhere. Without it, it is a description of the way from where you are.</li><li><code>.</code> here, <code>..</code> up, <code>~</code> home, <code>cd -</code> back.</li><li><code>ls -l</code> is a label with seven parts, and <code>ls -ltr</code> puts the newest one at the bottom.</li></ul>
<p>Something for today: go for a walk. Start in your home folder, go to <code>/</code>, then to <code>/etc</code>, look around, go to <code>/var/log</code>, and come back with <code>cd</code>. After every step type <code>pwd</code> before you do it, in your head, and only then in the shell. If you are right five times in a row, you will not get lost any more.</p>
''', kw=['namespace', 'mount', 'path resolution', 'dentry', 'chroot', 'mount namespace', 'openat2', 'Plan 9'])

K.quiz('e', 'What is the top folder of the Linux file tree called?', ['C:', 'The root, written /', 'home', 'top'], 1, 'One slash.', 'Everything starts at /, the root directory.')
K.quiz('e', 'Which folder holds your own files?', ['/etc', '/home/your-name', '/usr', '/bin'], 1, 'One folder per person.', 'Each user has a home folder under /home. ~ is a short way to write it.')
K.quiz('e', 'Which command prints the folder you are in?', ['cd', 'pwd', 'ls', 'where'], 1, 'Print working directory.', 'pwd prints the absolute path of the current folder.')
K.quiz('e', 'Which ls option shows hidden files?', ['-l', '-a', '-h', '-t'], 1, 'All.', '-a shows names that start with a dot.')
K.quiz('m', 'You are in /home/learner/logs. Where does cd .. take you?', ['/', '/home', '/home/learner', '/home/learner/logs/..'], 2, 'Up one level.', '.. is the parent of the current folder.')
K.quiz('m', 'Which path is absolute?', ['logs/app.log', './notes.txt', '/etc/hostname', '../asha'], 2, 'It starts with something special.', 'Only paths that start with / are absolute.')
K.quiz('m', 'Where should system wide settings files live?', ['/var', '/etc', '/tmp', '/opt'], 1, 'Text settings.', '/etc holds configuration such as /etc/hosts and /etc/passwd.')
K.quiz('m', 'Where do log files usually go?', ['/etc/log', '/var/log', '/usr/log', '/home/log'], 1, 'Data that varies.', '/var/log holds logs written while the system runs.')
K.quiz('m', 'What does cd - do?', ['Goes to /', 'Goes back to the previous folder', 'Goes home', 'Deletes the folder'], 1, 'Like a back button.', 'cd - switches to $OLDPWD and prints it.')
K.quiz('m', 'In ls -l, the first character is d. What is the item?', ['A device', 'A directory', 'A deleted file', 'A document'], 1, '- is a file, l is a link.', 'd marks a directory.')
K.quiz('h', 'You are in /etc. What is the absolute path of ../home/./learner/../asha?', ['/home/asha', '/etc/home/asha', '/home/learner/asha', '/asha'], 0, 'Resolve one name at a time.', '/etc then .. gives /, home gives /home, . stays, learner then .. return to /home, asha gives /home/asha.')
K.quiz('h', 'Why is /proc/cpuinfo not stored on any disk?', ['It is in memory cache', 'The kernel creates its contents at the moment you read it', 'It is a link to the disk', 'It is deleted at boot'], 1, 'proc is a pretend filesystem.', '/proc is a virtual filesystem filled by the kernel on demand.')
K.quiz('x', 'Two processes print different contents for ls /. What kernel feature most likely explains it?', ['Different shells', 'Mount namespaces or chroot give them different root trees', 'A broken disk', 'Different terminals'], 1, 'Containers.', 'Each process can have its own root directory and mount namespace.')

K.calc('e', 'How many folders do you go through to reach /home/learner/logs/app.log from the root, not counting / itself and not counting the file?', '3', 'Count the names between slashes, except the last.',
       ['Names: home, learner, logs, app.log.', 'app.log is the file.', eq('folders: home, learner, logs = 3')], check=3)
K.calc('e', 'You are in /home/learner/logs. How many times must you run cd .. to reach /?', '3', 'One level per cd ..', ['/home/learner/logs to /home/learner.', '/home/learner to /home.', eq('/home to /: 3 times')], check=3)
K.calc('m', 'ls -l shows a size of 4096 for a directory. How many kilobytes (KiB) is that?', '4', '1 KiB = 1,024 bytes.', ['Size in bytes: 4,096.', 'One KiB is 1,024 bytes.', eq('4,096 ÷ 1,024 = 4 KiB, which ls -lh shows as 4.0K')], check=4)
K.calc('m', 'From /home/learner/logs, a relative path to /home/asha needs how many .. steps before the name asha?', '2', 'Climb to the common parent.', ['Common parent of the two paths: /home.', 'From logs: up to learner (1), up to home (2).', eq('../../asha uses 2 .. steps')], check=2)
K.calc('m', 'The absolute path /home/learner/projects is 23 characters long. The relative path from /home/learner is projects. How many characters do you save?', '15', 'Count both.', ['Absolute: 23 characters.', 'Relative: projects has 8 characters.', eq('23 − 8 = 15')], check=23 - 8)
K.calc('h', 'The kernel follows at most 40 symbolic links while resolving one path. A chain of links each pointing to the next is 41 long. How many links too many is that?', '1', 'Compare with the limit.', ['Limit: 40.', 'Chain: 41.', eq('41 − 40 = 1 too many, so the kernel gives "Too many levels of symbolic links" (ELOOP)')], check=1)

K.must('One tree', 'Everything hangs from / (the root). Disks are mounted onto folders, there are no drive letters.')
K.must('FHS', '/etc settings, /home people, /var changing data and /var/log logs, /usr programs, /tmp temporary, /dev devices, /proc live kernel info.')
K.must('Paths', 'Absolute starts with /. Relative starts from pwd. . here, .. parent, ~ home, cd - previous folder.')
K.must('ls', '-l long, -a hidden, -h human sizes, -t newest first, -r reverse, -R recursive, -d the folder itself.')
K.must('Hidden files', 'A name starting with a dot is hidden from plain ls. It is a convention, not security.')

T = K.topic(
    slug='file-tree', topic='file-tree',
    step=(2, 'Files and folders', 'lx-basics-2', 'The single file tree, paths, making, copying, moving and deleting files and folders, wildcards, and reading files.', 'Beginner'),
    title='The file tree and paths', short='The file tree', badge='2.1', minutes=35, added='2026-11-23',
    lead='See how Linux puts every file in one tree that starts at /, what each standard folder is for, how absolute and relative paths work, and how to move around and look with pwd, cd and ls.',
    desc='The single directory tree and mounting, the Filesystem Hierarchy Standard (/etc, /home, /var, /usr, /tmp, /dev, /proc), merged /usr, absolute and relative paths, . .. ~ and cd -, pwd, cd, ls options, reading ls -l and hidden dotfiles.',
    summary='The single tree, standard folders (FHS), absolute and relative paths, pwd, cd and ls in depth, hidden files.',
    keywords=['file tree', 'root directory', 'fhs', 'path', 'absolute path', 'relative path', 'pwd', 'cd', 'ls', 'hidden files', '/etc', '/var', '/home'],
    recap='<p>One tree from /. Know the standard folders. Absolute paths start with /, relative ones start where you are. pwd tells you where, cd moves you, ls shows what is there.</p>')
