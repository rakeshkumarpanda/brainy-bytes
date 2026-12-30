# System administration 1.2: software packages. What a package and a repository are, apt update, upgrade, install,
# remove, purge, autoremove, search, show and list, manual and automatic packages, apt-mark hold, dpkg -l, -L, -S
# and -i, .deb files with dpkg-deb, sources files and signing keys, the RPM family (dnf, rpm), pacman and zypper,
# snap and flatpak, installing from source into /usr/local, unattended upgrades. Sources: apt(8), apt-get(8),
# apt-cache(8), apt-mark(8), sources.list(5), dpkg(1), dpkg-query(1), dpkg-deb(1), dnf(8), rpm(8), the Debian
# Policy Manual on maintainer scripts, the Ubuntu Server guide on unattended-upgrades.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('what', 'Packages, repositories and dependencies', f'''
<h3>The kit from the furniture shop</h3>
<p>You buy a shelf in a flat pack. In the box there are boards, 24 screws, a small bag with dowels, and instructions. On the box it says: &ldquo;Tool required: Phillips screwdriver, not included.&rdquo; If you do not have one, you have to get one first, otherwise the box is of no use to you.</p>
<p>A program for Linux comes in such a box, and it is called a package. In it are the files of the program, and also a delivery note with its name and version, the instructions for setting it up, and the list of what else is needed. This last one is called the dependencies. If a program needs another one, and that one needs a third, then you would be on the road all day with boxes made of wood. That is why there is somebody who does it for you: the package manager.</p>
{table(['Family', 'Package file', 'Low-level tool', 'Everyday tool', 'Used by'], [
    ['Debian', '<code>.deb</code>', 'dpkg', 'apt', 'Debian, Ubuntu, Linux Mint, Raspberry Pi OS'],
    ['Red Hat', '<code>.rpm</code>', 'rpm', 'dnf (yum on old systems)', 'Fedora, RHEL, Rocky Linux, AlmaLinux'],
    ['Arch', '<code>.pkg.tar.zst</code>', 'pacman', 'pacman', 'Arch Linux, Manjaro'],
    ['SUSE', '<code>.rpm</code>', 'rpm', 'zypper', 'openSUSE, SUSE Linux Enterprise']])}
<p>There are several of them, and they are like supermarket chains. The shelves are arranged differently, but in every one you will find milk. If you have learned <code>apt</code>, you will find your way about with <code>dnf</code> in ten minutes.</p>
<p>The shop itself is called a repository. It is a server on which the distribution has collected thousands of packages that fit together. This is a great difference from the world in which you search the internet for a program, click on &ldquo;Download&rdquo;, and hope that you have landed on the right page. Here somebody has checked it beforehand, and everything comes from one source.</p>
{play('lx-apt')}
<p>Choose a package in the animation and watch the stages. First it is worked out what else is needed. Then it is fetched. Then unpacked. Then set up. When you remove something, notice at the end what is left over and is then no longer needed.</p>
{run('Where packages come from on Ubuntu 24.04', """grep -v '^#' /etc/apt/sources.list.d/ubuntu.sources | grep .
dpkg -S /usr/bin/ls /usr/bin/sudo /usr/sbin/useradd
dpkg -l bash coreutils
apt-cache policy cowsay""", note='The sources file names the servers, the releases (noble is the code name of Ubuntu 24.04) and the components: main and restricted are supported by Canonical, universe and multiverse by the community. dpkg -S tells which package owns a file. In dpkg -l, ii means desired install and actually installed. apt-cache policy shows the version that is installed and the version apt would install, with the repository it comes from.')}
<p>The first file is the list of the shops at which your computer buys. <code>Suites: noble</code> is the edition, &ldquo;noble&rdquo; is the nickname of Ubuntu 24.04. With 26.04 it says &ldquo;resolute&rdquo; there. Beside it stands <code>noble-security</code>, the counter at which there are only corrections for security.</p>
<p><code>Signed-By</code> is the seal. Every list of the shop is signed, and the key with which this can be checked lies on your computer. So it does not matter if somebody on the way exchanges a box. The seal would be broken, and apt refuses it. That is also why it is allowed for the address to begin with <code>http</code> and not with <code>https</code>.</p>
<p>Then a very useful question: <code>dpkg -S /usr/bin/ls</code>, which box does this come from. Everything in <code>/usr/bin</code> came in some box. If you come across an unknown program on a server, this is the first thing you should ask. If the answer is &ldquo;no path found&rdquo;, then somebody has put it there by hand.</p>
{note('The Signed-By key in the sources file is how apt knows that the package lists are genuine. Only add a third-party repository when you trust its owner, because its packages run their scripts as root.', 'warn')}
''', kw=['package', 'package manager', 'repository', 'dependencies', '.deb', '.rpm', 'dpkg -S', 'dpkg -l', 'sources.list', 'ubuntu.sources', 'main universe', 'apt-cache policy'])

K.lesson('apt', 'Installing, upgrading and removing with apt', f'''
<h3>The three sentences that you will say every week</h3>
<p>In everyday life you need three commands, and it pays to understand the difference between the first two.</p>
<p><code>apt update</code> does not update anything. It fetches the latest catalogue. Afterwards your computer knows what there is, and nothing on it has changed. <code>apt upgrade</code> then looks in the catalogue and exchanges what is out of date. So always the two together, in this order. If you order from last year&rsquo;s catalogue, you must not be surprised if the thing is no longer available. &ldquo;404 Not Found&rdquo; when installing means almost always: the catalogue is too old.</p>
{cmdtable([
    ('sudo apt update', 'Download fresh package lists from every repository. Run it before installing or upgrading', 'sudo apt update'),
    ('sudo apt upgrade', 'Install newer versions of installed packages', 'sudo apt update && sudo apt upgrade'),
    ('sudo apt full-upgrade', 'Upgrade even when packages must be added or removed to do it', 'sudo apt full-upgrade'),
    ('sudo apt install PKG...', 'Install packages and their dependencies', 'sudo apt install -y nginx'),
    ('sudo apt remove PKG', 'Remove the package, keep its configuration files', 'sudo apt remove nginx'),
    ('sudo apt purge PKG', 'Remove the package and its configuration files', 'sudo apt purge nginx'),
    ('sudo apt autoremove', 'Remove automatic dependencies that nothing needs any more', 'sudo apt autoremove'),
    ('apt search WORD, apt show PKG', 'Find packages, show details', 'apt show jq'),
    ('apt list --installed, --upgradable', 'List installed packages, or ones with updates', 'apt list --upgradable'),
    ('apt-mark hold PKG, apt-mark unhold PKG', 'Keep a package at its current version', 'sudo apt-mark hold postgresql-16')])}
{run('Install, use and remove a package, run as root', """apt-get install -y -q cowsay 2>&1 | grep -v -e 'Reading database' -e '^debconf'
dpkg -L cowsay | grep games/
/usr/games/cowsay "installed by apt"
apt-mark showauto | grep -x libtext-charwidth-perl
apt-get remove -y -q cowsay 2>&1 | grep -v 'Reading database'
apt-get autoremove -y -q 2>&1 | grep -v 'Reading database'""", root=True, note='apt pulled in libtext-charwidth-perl because cowsay depends on it, and marked it as automatic. The program went to /usr/games, which is not in the PATH of root or sudo, so it needs the full path. Removing cowsay left the automatic package behind until autoremove cleaned it up. Scripts use apt-get, because apt itself warns that its output may change between versions.')}
<p>Read the output once in full, since it tells you everything. It is going to be installed: cowsay. In addition: another one, because the first needs it. This will be fetched, and so much space will be used. The two are unpacked one after another and set up. Then a cow says something. It is no use at all, and has been making people happy since the nineties.</p>
<p>When it is removed, something nice happens. &ldquo;The following package was automatically installed and is no longer required.&rdquo; apt has made a note of the fact that you never wanted the second one yourself. It only came along because of the first. With <code>autoremove</code> it goes too. It is like the lodger&rsquo;s dog that ought to move out when the lodger does.</p>
{note('Read the plan before you answer Y. Upgrades and removals can list far more packages than you expect, for example when a library change removes a desktop or a database server.', 'warn')}
<p>Take this note seriously. Before it does something, apt shows you a plan and waits for your Y. Most people press Y without reading, and in ninety-nine cases that is fine. In the hundredth it says &ldquo;The following packages will be REMOVED:&rdquo;, and in the list stands the whole desktop. So get into the habit of looking at least at this one word. REMOVED is written in capitals for a reason.</p>
<p>A word on speed. Many people type <code>sudo apt install -y</code> out of habit. The <code>-y</code> says: do not ask me, the answer is yes. In a script that is right, since nobody is there. By hand it takes away the one moment in which you could have read the plan. So get used to typing it only where nobody could answer.</p>
<p>It is also worth knowing what <code>Suggested packages</code> means in the output. These are recommendations by the person who packed the box, like &ldquo;goes well with this&rdquo; on a menu. They are not installed. If a function is missing in a program, a function that the documentation describes, look in this line first. It is often in one of them.</p>
<h3>Remove, or remove completely</h3>
<p><code>remove</code> takes the program away and leaves its settings. If you install it again next week, everything is as it was. <code>purge</code> takes the settings too. If a service behaves strangely and you want to begin again from the beginning, remove is not enough, since the crooked configuration is still there. Then you need purge.</p>
''', kw=['apt update', 'apt upgrade', 'apt full-upgrade', 'apt install', 'apt remove', 'apt purge', 'apt autoremove', 'apt search', 'apt show', 'apt list --installed', 'apt-mark hold', 'apt-get', 'automatic packages'])

K.lesson('deb', 'Inside a .deb file, and dpkg', f'''
<h3>A look inside the box</h3>
<p>What is really in such a file. You can open it without installing it, and it is worth doing once so that it loses its mystery.</p>
{cmdtable([
    ('dpkg -l [PKG]', 'List installed packages, with their state', 'dpkg -l | grep nginx'),
    ('dpkg -L PKG', 'Every file a package installed', 'dpkg -L openssh-server'),
    ('dpkg -S FILE', 'Which package owns a file', 'dpkg -S /usr/bin/ssh'),
    ('dpkg-deb -I FILE.deb, dpkg-deb -c FILE.deb', 'Show the control facts, list the files inside', 'dpkg-deb -c tool.deb'),
    ('sudo dpkg -i FILE.deb', 'Install a .deb file. It does not fetch dependencies', 'sudo dpkg -i ./tool.deb'),
    ('sudo apt install ./FILE.deb', 'Install a local .deb and fetch its dependencies from the repositories', 'sudo apt install ./tool_1.0_amd64.deb')])}
{run('Look inside a .deb file', """apt-get download figlet 2>/dev/null
ls *.deb
dpkg-deb -I figlet_*.deb | sed -n '1,8p'
dpkg-deb -I figlet_*.deb | grep -E '^ (Package|Version|Depends|Installed-Size):'
dpkg-deb -c figlet_*.deb | grep -E 'bin/'""", note='apt-get download fetched the file without installing it, so it worked as a normal user. The control part has the package facts and maintainer scripts such as postinst, which runs after the files are unpacked, and prerm, which runs before removal. The data part puts the programs in /usr/bin, the main one under the name figlet-figlet.')}
<p>A <code>.deb</code> consists of two parts. In one are the files, already sorted into folders as they will lie later, <code>./usr/bin/figlist</code>. When it is unpacked, they are simply laid into the big tree. In the other is the delivery note, and in it are small scripts too: <code>postinst</code> runs after the installation, <code>prerm</code> before the removal.</p>
<p>Look at these scripts for a moment longer. They run as root. This means: if you install a package from an unknown source, you give a stranger the key to the machine room, for as long as they like. It does not have to be the program that is dangerous. The setting up is enough. Hence the advice in every manual to take packages only from sources that you trust.</p>
{run('Install and remove it with dpkg, run as root', """dpkg -i /home/learner/figlet_*.deb 2>&1 | grep -v -e 'Reading database' -e 'warning:'
figlet Hi
dpkg -r figlet 2>&1 | grep -v 'Reading database'""", root=True, keep=True, note='figlet only needs libc6, which every system has, so dpkg could install it alone. With a missing dependency dpkg would stop and leave the package half configured, and sudo apt install -f would then fetch what is missing. The postinst script registered /usr/bin/figlet through update-alternatives.')}
<p><code>dpkg</code> is the worker who carries the boxes. He unpacks and puts things away. He does not know of any shop, and he does not fetch any screwdrivers. If something is missing, he stops halfway and says so. <code>apt</code> is the one who plans, orders and then calls the worker. If you have downloaded a single file, take <code>sudo apt install ./file.deb</code>, with the <code>./</code> in front. Then the planner looks after it and fetches what is missing.</p>
''', kw=['dpkg', 'dpkg -i', 'dpkg -L', 'dpkg -r', 'dpkg-deb', '.deb file', 'control archive', 'maintainer scripts', 'postinst', 'apt install ./file.deb', 'apt-get download', 'apt install -f'])

K.lesson('other', 'Other package managers, universal packages and source builds', f'''
<h3>Other shops, and things without a shop</h3>
<p>If you change to Fedora or openSUSE, you need this translation table. The ideas are the same everywhere: fetch the catalogue, install, remove, search, ask who something belongs to.</p>
<p>Try to read the table by rows and not by columns. In each row the same sentence stands in four dialects. If you ever have to sit down at an unfamiliar system, first find out which one it is, with <code>cat /etc/os-release</code>, and then take the matching column. Nobody knows all four by heart, and nobody has to.</p>
{table(['Task', 'Debian, Ubuntu (apt)', 'Fedora, RHEL (dnf)', 'Arch (pacman)', 'openSUSE (zypper)'], [
    ['refresh lists', '<code>apt update</code>', '<code>dnf makecache</code> (also automatic)', 'part of <code>pacman -Syu</code>', '<code>zypper refresh</code>'],
    ['upgrade all', '<code>apt upgrade</code>', '<code>dnf upgrade</code>', '<code>pacman -Syu</code>', '<code>zypper update</code>'],
    ['install', '<code>apt install PKG</code>', '<code>dnf install PKG</code>', '<code>pacman -S PKG</code>', '<code>zypper install PKG</code>'],
    ['remove', '<code>apt remove PKG</code>', '<code>dnf remove PKG</code>', '<code>pacman -R PKG</code>', '<code>zypper remove PKG</code>'],
    ['search', '<code>apt search WORD</code>', '<code>dnf search WORD</code>', '<code>pacman -Ss WORD</code>', '<code>zypper search WORD</code>'],
    ['which package owns a file', '<code>dpkg -S FILE</code>', '<code>rpm -qf FILE</code>', '<code>pacman -Qo FILE</code>', '<code>rpm -qf FILE</code>'],
    ['files of a package', '<code>dpkg -L PKG</code>', '<code>rpm -ql PKG</code>', '<code>pacman -Ql PKG</code>', '<code>rpm -ql PKG</code>'],
    ['history', '<code>/var/log/apt/history.log</code>', '<code>dnf history</code>', '<code>/var/log/pacman.log</code>', '<code>/var/log/zypp/history</code>']])}
<p>Sometimes what you are looking for is not in the shop, or it is there in a version that is two years old. That is not carelessness. A distribution such as Ubuntu LTS holds its versions on purpose, so that nothing under your feet changes for years. It corrects security holes, but it does not bring any new functions. For a server that is a blessing. For a drawing program it is sometimes annoying.</p>
{table(['Way', 'Example', 'Good for', 'Watch out for'], [
    ['snap', '<code>sudo snap install code --classic</code>', 'apps bundled with their libraries, updated automatically', 'larger downloads, mainly Ubuntu'],
    ['Flatpak', '<code>flatpak install flathub org.gimp.GIMP</code>', 'desktop apps from Flathub, run in a sandbox', 'desktop use, not servers'],
    ['AppImage', '<code>chmod +x Tool.AppImage && ./Tool.AppImage</code>', 'one file that runs without installing', 'no automatic updates'],
    ['Language managers', '<code>pip</code>, <code>npm</code>, <code>cargo</code>', 'libraries for your own projects', 'use virtual environments, never sudo pip'],
    ['From source', '<code>./configure && make && sudo make install</code>', 'newest versions, custom builds', 'apt does not know these files, so no updates or clean removal']])}
<p>Snap, Flatpak and AppImage bring everything along that they need, like a camper van in which the kitchen is already built in. It is larger than a tent, but you do not need a campsite with a washroom. Language managers such as <code>pip</code> and <code>npm</code> are for the libraries of your own projects. Never run them with sudo. They would write into the same folders as apt, and then two people are putting things into the same cupboard without knowing about each other. On newer systems pip itself refuses this, with the words &ldquo;externally-managed-environment&rdquo;. It is not a fault. It is a guard rail.</p>
{shape('Building from source (the GNU convention)', """tar xf tool-2.1.tar.gz && cd tool-2.1
./configure --prefix=/usr/local     # check the system, write the Makefile
make                                # compile
sudo make install                   # copy into /usr/local/bin, /usr/local/lib ...""", note='/usr/local is kept for software that the package manager does not manage, so the two never overwrite each other. /usr/local/bin comes before /usr/bin in PATH.')}
<p>And finally the oldest way: fetch the source code and build it yourself. <code>configure</code> looks at what is there on your computer, <code>make</code> builds, <code>make install</code> puts it in place. What is built in this way belongs in <code>/usr/local</code>, because apt never touches that. The price is that from now on you are the package manager. Nobody will tell you when there is a security hole in it.</p>
''', kw=['dnf', 'rpm -qf', 'yum', 'pacman', 'zypper', 'snap', 'flatpak', 'AppImage', 'build from source', './configure make make install', '/usr/local', 'apt vs dnf'])

K.lesson('practice', 'Practice: install a tool in the practice shell', f'''
<h3>Your turn</h3>
<p>In the practice shell you look for a tool, install it, use it and remove it. While doing so read the outputs as if you had to explain them to somebody afterwards. What has been fetched. Why did others come too. What is left over after removing.</p>
{lab('Find, install, use and remove jq', [
    ('Try to run jq, which is not installed yet.', 'jq --version', [{'cmd': r'^\s*jq\b'}, {'code': 127}]),
    ('Refresh the package lists.', 'sudo apt update', [{'cmd': r'sudo\s+apt(-get)?\s+update'}, {'out': 'Reading package lists'}]),
    ('Search for packages about JSON.', 'apt search json', [{'cmd': r'apt(-cache)?\s+search'}, {'out': '^jq/'}]),
    ('Install jq without being asked to confirm.', 'sudo apt install -y jq', [{'exists': '/usr/bin/jq'}]),
    ('Print the version of jq.', 'jq --version', [{'out': '^jq-1\\.7\\.1$'}]),
    ('Use jq to print the name from the JSON {"name": "web1"}.', """echo '{"name": "web1"}' | jq -r .name""", [{'out': '^web1$'}]),
    ('Find which package owns /usr/bin/jq.', 'dpkg -S /usr/bin/jq', [{'out': '^jq: /usr/bin/jq$'}]),
    ('Remove jq without confirming.', 'sudo apt remove -y jq', [{'gone': '/usr/bin/jq'}]),
    ('Remove the libraries that came with it.', 'sudo apt autoremove -y', [{'gone': '/usr/lib/x86_64-linux-gnu/libjq.so.1'}])])}
''', kw=['apt practice', 'install jq', 'apt lab', 'dpkg -S practice', 'autoremove practice'])

K.lesson('levels', 'Software management from school to research', f'''
<h3>How a program gets into the shop</h3>
<p>It is interesting to know who actually fills the shelves. Somebody writes a program and publishes the source code. Somebody else, a volunteer or an employee of the distribution, takes it, builds it, writes the delivery note, tests whether it gets on with all the others, and puts it on the shelf. This person is called the maintainer. Many of them look after a handful of packages in their spare time. If you report a bug in a package, it is often one human being who reads it in the evening.</p>
<p>From this follows how one ought to behave. A clear report with the version, with what you did, and with what came out instead, is a present. A sentence such as &ldquo;does not work&rdquo; is not. And if you use something every day that is free of charge, a thank you now and then does no harm. It is astonishing how rarely maintainers receive one.</p>
<h3>Why an update is more than an update</h3>
<p>When a hole becomes known in a widely used library, a race begins. The correction is published, and with it everybody can also see where the hole was. From that moment on there are people who search the internet for computers that have not yet fetched the correction. Often it takes less than a day. That is why most Linux systems today fetch security updates by themselves, with <code>unattended-upgrades</code>. For your own computer leave that switched on.</p>
<p>With servers people weigh things up. Security corrections, automatically and at once. New versions of something on which the business depends, only after they have been tried out on a copy. With <code>apt-mark hold</code> you nail a package down. But a nail needs a reminder. A package that has been held for three years and forgotten is an open window.</p>
<p>From version 3.2 on, which appeared in spring 2026, apt has something for which people had been asking for twenty years, a memory with an undo button. <code>apt history-list</code> shows all the operations with their numbers, <code>apt history-undo 42</code> takes back one of them. For older versions there is only the log in <code>/var/log/apt/history.log</code>, and you have to do the undoing yourself. Do not rely on the button blindly, though. It brings back the old package, but not the old data, if the new version has already converted them.</p>
{ladder(
    '<p>Install software from the distribution’s repositories with the package manager. Run sudo apt update and sudo apt upgrade often, because most updates are security fixes.</p>',
    '<p>Servers install security updates automatically with unattended-upgrades on Debian and Ubuntu, or dnf-automatic on Fedora and RHEL, and reboot in a planned window when the kernel changes (needrestart and /var/run/reboot-required tell you). Pin important versions with apt-mark hold, and read /var/log/apt/history.log to see what changed and when.</p>',
    '<p>Companies mirror repositories (aptly, Pulp, Artifactory) so every server installs exactly the same tested versions. Configuration management (Ansible, Puppet, Salt) states which packages must be present. Container images and image-based systems such as Fedora Silverblue or Ubuntu Core replace package by package upgrades with whole images that are swapped and can be rolled back.</p>',
    '<p>Reproducible builds aim for identical binary packages from identical source, so anyone can check that a package matches its code. Debian, Arch and others track this at reproducible-builds.org. Nix and Guix install every package under a path made from a hash of all its inputs, which allows many versions side by side and atomic rollbacks. The 2024 xz-utils backdoor showed why supply chain checks matter.</p>')}
{scene('the upgrade that broke production', '<p>An admin ran <code>sudo apt full-upgrade -y</code> on a database server on a Friday evening. A new major version of the database package was pulled in, and the service did not start because its data needed a migration. Since then, the team holds the database package with <code>apt-mark hold</code>, lets unattended-upgrades install only security updates, tests every upgrade on a staging copy first, and reads <code>/var/log/apt/history.log</code> after each change.</p>')}
<h3>A second example: the printer at the library</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a town library in Alentejo a Linux computer stands at the counter, and one morning the label printer does not print any more. Yesterday it did. Inês, who takes care of the computers on the side, asks the first question that one should always ask: what has changed.</p>
<p><code>grep -A3 "Start-Date" /var/log/apt/history.log | tail -8</code> tells her. At 6.14 this morning four packages were renewed automatically, and among them is <code>cups</code>, the print service. So she now knows not only that something was changed but what.</p>
<p>She does not simply turn everything back. First she looks at the changes with <code>apt changelog cups</code>. There stands a sentence saying that an old protocol is now switched off by default because it was insecure. The label printer is from 2011 and knows only this one. She has a choice: go back to the old version, which has a hole, or switch the protocol on again for this one printer. She does the second, and writes on a note under the counter why.</p>
<p>It took twenty minutes. Three things made it possible. There was a log. The version had a history that somebody had written. And only four things had changed, and not four hundred, because the updates come every day and not once a year. Whoever updates rarely has fewer interruptions, but at each one a haystack.</p>
<p>There is one more thing to learn from this morning. The updates ran at 6.14, before the library opened. If they had come at eleven, the counter would have been full. When something is changed is just as much a decision as what. You can set the time in the timer that you know from the chapter on scheduling, <code>apt-daily-upgrade.timer</code>.</p>
<h3>A wrong belief: &ldquo;never change a running system&rdquo;</h3>
<p>This sentence is popular and comes from a time in which computers were not connected with one another. Today a running system changes even if you do not touch it. It gets older, and the list of its known holes gets longer. After three years without an update the leap is so great that nobody dares to make it, and then it stands there for another three. So the sentence ought to be: change it often, in small steps, and with a way back.</p>
<h3>What you should take with you</h3>
<ul><li>A package contains files, a delivery note, and scripts that run as root.</li><li><code>apt update</code> fetches the catalogue, <code>apt upgrade</code> exchanges. Always in this order.</li><li>Read the plan before the Y, especially the word REMOVED.</li><li><code>dpkg -S file</code> tells you which package a file belongs to, <code>dpkg -L package</code> what is in it.</li><li>Install only from sources that you trust. Nothing with <code>sudo pip</code>.</li><li>Security updates automatically, large changes after a trial, and a look at the history log if something suddenly does not work.</li></ul>
<p>Something for today: choose three programs that you use often, and find out which package each belongs to, with <code>dpkg -S $(readlink -f $(which name))</code>. Then look at when something was last changed on your computer, in <code>/var/log/apt/history.log</code>. If the last entry is older than a month, you know what to do now.</p>
''', kw=['unattended-upgrades', 'dnf-automatic', 'reboot-required', 'apt history.log', 'repository mirror', 'Ansible packages', 'image based OS', 'reproducible builds', 'Nix', 'Guix', 'supply chain', 'xz backdoor'])

K.quiz('e', 'Which command downloads fresh package lists on Ubuntu?', ['sudo apt upgrade', 'sudo apt update', 'sudo apt refresh', 'sudo apt list'], 1, 'Update the lists.', 'update only refreshes the lists.')
K.quiz('e', 'Which package file type does Fedora use?', ['.deb', '.rpm', '.apk', '.exe'], 1, 'Red Hat.', 'RPM packages.')
K.quiz('e', 'Which command installs a package on Debian?', ['sudo apt install PKG', 'sudo dnf install PKG', 'sudo pacman -S PKG', 'sudo get PKG'], 0, 'apt.', 'apt install.')
K.quiz('e', 'What is a dependency?', ['A virus', 'Another package that a package needs', 'A backup', 'A user group'], 1, 'Needs.', 'apt installs dependencies automatically.')
K.quiz('m', 'What is the difference between apt remove and apt purge?', ['None', 'purge also deletes configuration files', 'remove deletes more', 'purge only works on Fedora'], 1, 'Config.', 'remove keeps the configuration files.')
K.quiz('m', 'Which command shows which package owns /usr/bin/ssh?', ['dpkg -L /usr/bin/ssh', 'dpkg -S /usr/bin/ssh', 'apt show /usr/bin/ssh', 'which ssh'], 1, 'Search.', 'dpkg -S searches the file lists.')
K.quiz('m', 'Why should scripts use apt-get rather than apt?', ['apt-get is faster', 'apt’s output may change between versions', 'apt needs a desktop', 'apt cannot install'], 1, 'Stable interface.', 'apt warns about its unstable CLI.')
K.quiz('m', 'What does apt autoremove remove?', ['All packages', 'Automatic dependencies that nothing needs', 'Old kernels only', 'Configuration files'], 1, 'Orphans.', 'Automatic packages no longer required.')
K.quiz('m', 'Which command keeps a package at its current version?', ['apt-mark hold PKG', 'apt freeze PKG', 'dpkg -l PKG', 'apt lock PKG'], 0, 'Hold.', 'apt-mark hold.')
K.quiz('h', 'dpkg -i stopped because a dependency is missing. What fixes it?', ['Reboot', 'sudo apt install -f', 'sudo dpkg --force-all', 'Delete /var/lib/dpkg'], 1, 'Fix broken.', 'apt -f fetches the missing dependencies.')
K.quiz('h', 'Where does software built with ./configure && make install go by default?', ['/usr/bin', '/usr/local', '/opt/apt', '/home'], 1, 'Local.', 'The default prefix is /usr/local.')
K.quiz('h', 'What is the rpm equivalent of dpkg -L PKG?', ['rpm -qf PKG', 'rpm -ql PKG', 'rpm -i PKG', 'rpm -e PKG'], 1, 'Query list.', 'rpm -ql lists the files.')
K.quiz('h', 'Which maintainer script runs after a package’s files are unpacked?', ['prerm', 'postinst', 'preinst', 'postrm'], 1, 'After install.', 'postinst runs after unpacking.')
K.quiz('x', 'What guarantees that apt’s package lists were not changed by an attacker?', ['HTTPS only', 'The Release file signed with the repository key, with hashes of the lists', 'File names', 'dpkg -S'], 1, 'Signed.', 'The signature covers hashes of the lists, which cover each .deb.')

K.calc('e', 'apt says it will install 3 new packages and 0 others change. How many packages appear on the NEW line?', '3', 'Count them.', ['The summary says 3 newly installed.', 'All of them are new.', eq('3')], check=3)
K.calc('e', 'jq needs libjq1, and libjq1 needs libonig5. How many packages does sudo apt install jq add on a fresh system?', '3', 'Follow the chain.', ['jq itself.', 'libjq1 and libonig5.', eq('1 + 2 = 3')], check=3)
K.calc('m', 'cowsay is 91 KiB and libtext-charwidth-perl 41 KiB. How many KiB do both use?', '132', 'Add them.', ['91 + 41.', 'apt shows it as 135 kB, since it multiplies by 1024 and divides by 1000.', eq('132 KiB')], check=132)
K.calc('m', 'Downloads of 18572 and 9358 bytes. What is the total in bytes?', '27930', 'apt shows 27.9 kB.', ['18572 + 9358.', 'Divide by 1000 for kB.', eq('27930 B')], check=27930)
K.calc('h', 'Removing jq frees 113 KiB. How many bytes is that?', '115712', 'Times 1024.', ['1 KiB is 1024 bytes.', '113 × 1024.', eq('115712 B')], check=115712)
K.calc('h', 'A server has 41 upgradable packages and you hold 2 of them. How many will apt upgrade install?', '39', 'Holds are skipped.', ['Held packages stay.', '41 − 2.', eq('39')], check=39)

K.must('apt', 'sudo apt update, then upgrade. install, remove, purge (also config), autoremove, search, show, list --installed.')
K.must('dpkg', 'dpkg -l lists, -L files of a package, -S owner of a file, -i installs a .deb without dependencies.')
K.must('Repositories', 'Listed in /etc/apt/sources.list.d, signed with keys. Add third-party ones only when you trust them.')
K.must('Other families', 'dnf and rpm (Fedora, RHEL), pacman (Arch), zypper (SUSE). snap and Flatpak bundle apps.')
K.must('Safe habits', 'Read the plan before Y, use apt-get in scripts, hold critical packages, automatic security updates, build from source into /usr/local.')

T = K.topic(
    slug='packages', topic='packages',
    step=(1, 'Users and software', 'lx-admin-1', 'Manage accounts, groups and sudo rights, and install, update and remove software with package managers.', 'Intermediate'),
    title='Installing software: apt, dpkg and other package managers', short='Packages', badge='1.2', minutes=50, added='2026-11-23',
    lead='Install, upgrade and remove software with apt, understand repositories, dependencies and .deb files, translate the commands to dnf, pacman and zypper, and know when snap, Flatpak or a source build makes sense.',
    desc='Packages, repositories and signing, apt update, upgrade, full-upgrade, install, remove, purge, autoremove, search, show and list, automatic packages and apt-mark hold, dpkg -l, -L, -S and -i, dpkg-deb and maintainer scripts, dnf and rpm, pacman, zypper, snap, Flatpak, AppImage, building from source into /usr/local, and unattended upgrades.',
    summary='Repositories and dependencies, apt and dpkg, .deb files, other package managers, snap and Flatpak, source builds.',
    keywords=['apt', 'apt-get', 'dpkg', 'deb', 'rpm', 'dnf', 'pacman', 'zypper', 'snap', 'flatpak', 'repository', 'dependency'],
    recap='<p>Package managers install software from signed repositories with all its dependencies. apt update refreshes the lists, apt upgrade installs fixes, and install, remove, purge and autoremove manage packages, while dpkg works with single .deb files and the database of installed files. dnf, pacman and zypper do the same jobs on other distributions.</p>')
