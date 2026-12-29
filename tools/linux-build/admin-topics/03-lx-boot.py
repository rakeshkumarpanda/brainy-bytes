# System administration 2.1: boot and systemd. Firmware (UEFI, BIOS), GRUB and /etc/default/grub, the kernel and its
# command line, the initramfs, systemd as PID 1, targets and the old runlevels, unit types and unit files, unit file
# locations and drop-ins, systemd-analyze verify, systemctl start, stop, restart, reload, enable, disable, mask,
# status, is-active, --failed, daemon-reload, writing a service with Restart= and User=, sandboxing options, rescue
# and emergency targets. Sources: bootup(7), systemd(1), systemd.unit(5), systemd.service(5), systemd.special(7),
# systemd.exec(5), systemctl(1), systemd-analyze(1), the GRUB manual, initramfs-tools(7), dracut(8).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('boot', 'How Linux starts: firmware to login', f'''
<h3>The theatre at six in the evening</h3>
<p>At six in the evening a theatre is dark. Then the caretaker comes, unlocks the back door and switches on the main fuse. He lets in the stage manager. She checks whether the stage is safe, and switches on the working lights. Then come the technicians, for sound, for light, for the curtain. Some of them can work at the same time. Others have to wait: nobody can check the microphones before there is electricity. At half past seven the doors open, and you walk in and see a theatre in which everything is ready.</p>
<p>When you switch on a computer, it is the same. In the first moment it knows nothing. It does not know what a file is. Within half a minute somebody hands over to somebody else five times, and each one can do a little more than the one before.</p>
{table(['Stage', 'What it does', 'Where it is configured'], [
    ['Firmware (UEFI or BIOS)', 'tests the hardware and starts a boot loader from the disk', 'firmware setup screen, the EFI System Partition at /boot/efi'],
    ['Boot loader (GRUB)', 'shows the menu, loads the kernel and initramfs, passes the kernel command line', '<code>/etc/default/grub</code>, then <code>sudo update-grub</code> writes /boot/grub/grub.cfg'],
    ['Kernel', 'detects the hardware, starts memory management and drivers', '/boot/vmlinuz-VERSION, the command line in /proc/cmdline'],
    ['initramfs', 'a small file system in memory that loads the drivers for the real root disk and mounts it', 'built by update-initramfs (Debian, Ubuntu 24.04) or dracut (Fedora, RHEL, Ubuntu 26.04)'],
    ['systemd (PID 1)', 'mounts file systems from /etc/fstab and starts services until the default target is reached', 'unit files in /usr/lib/systemd/system and /etc/systemd/system'],
    ['Login', 'getty on text consoles, a display manager on desktops, sshd for remote logins', 'the units getty@.service, gdm.service, ssh.service']])}
<p>The firmware is the caretaker with the key. It sits in a chip on the board, looks to see whether the memory and the disk are there, and knows where the next one is to be found. The boot loader is the first program from the disk. It shows a menu, if you want it to, and loads the kernel. The kernel gets to know the hardware.</p>
<p>Then there is a hen and egg problem. The kernel wants to open the disk. For that it needs a driver. The driver is on the disk. The solution is a small suitcase that the boot loader has brought along straight away, the initramfs. It contains just enough tools to open the real disk. After that it is put away.</p>
<p>And then comes the stage manager, systemd. It gets process number 1, and from now on everything else is its responsibility.</p>
{play('lx-boot')}
<p>The animation has a menu with faults. Use it. Choose &ldquo;broken boot loader&rdquo;, then &ldquo;root disk not found&rdquo;, then &ldquo;typo in /etc/fstab&rdquo;. Each time the start stops at a different point, and the screen looks different. That is the practical value of this lesson. If one day a computer does not start, then what you see on the screen tells you which of the five was the last one to be at work, and there you look.</p>
<p>There is one more thing that you can take from the animation, namely the way back. If a new kernel does not start, the old one is still there. Most systems keep two or three of them for exactly this reason, and in the menu of the boot loader you find them under &ldquo;Advanced options&rdquo;. So a failed kernel update is hardly ever a disaster. You choose the previous one, the computer starts as it did yesterday, and you have time to look into it.</p>
{table(['Target', 'Old runlevel', 'Meaning'], [
    ['<code>poweroff.target</code>', '0', 'switch off'],
    ['<code>rescue.target</code>', '1', 'single user, basic system, for repairs'],
    ['<code>multi-user.target</code>', '2, 3, 4', 'full system with networking, text logins, the usual target of servers'],
    ['<code>graphical.target</code>', '5', 'multi-user plus a graphical login'],
    ['<code>reboot.target</code>', '6', 'restart'],
    ['<code>emergency.target</code>', 'none', 'only a root shell, root file system read-only, used when even rescue fails']])}
<p>A target is a state that is to be reached: &ldquo;ready for the performance&rdquo;, &ldquo;ready for a rehearsal without an audience&rdquo;, &ldquo;only the emergency lighting&rdquo;. A server goes to <code>multi-user.target</code>, a desktop computer on to <code>graphical.target</code>. For repairs there is <code>rescue.target</code>. In former times they had numbers from 0 to 6 and were called runlevels. In old instructions you will still read &ldquo;runlevel 3&rdquo;.</p>
{run('Targets and the old runlevel names on a real system', """ls -l /lib/systemd/system/runlevel*.target | awk '{print $9, $10, $11}'
systemctl --root=/ get-default""", note='The runlevel names still exist as links to targets, so old scripts keep working. This system boots into graphical.target by default. A server would usually use multi-user.target, set with sudo systemctl set-default multi-user.target.')}
{note('To reach a rescue shell on a machine that does not boot, press e in the GRUB menu, add <code>systemd.unit=rescue.target</code> (or emergency.target) to the line that starts with linux, and boot with Ctrl+X. The change lasts for one boot only.')}
<p>This note is a spare key. Write it down on paper. If the computer does not start, you cannot look it up on it.</p>
''', kw=['boot process', 'UEFI', 'BIOS', 'GRUB', 'update-grub', 'kernel command line', 'initramfs', 'dracut', 'systemd PID 1', 'targets', 'runlevels', 'multi-user.target', 'rescue mode', 'emergency mode'])

K.lesson('units', 'Units and unit files', f'''
<h3>A card for every task</h3>
<p>The stage manager has a card index. For every task there is a card: what is to be done, who does it, what has to be finished beforehand, and what is to happen if it goes wrong. She does not have to know how a sound system works. She only has to be able to read the card.</p>
<p>These cards are called units, and they are small text files.</p>
{table(['Type', 'Manages', 'Example'], [
    ['<code>.service</code>', 'a program, often a background daemon', 'ssh.service, nginx.service'],
    ['<code>.timer</code>', 'starts a service on a schedule', 'apt-daily.timer'],
    ['<code>.socket</code>', 'a network or local socket, which starts its service on the first connection', 'ssh.socket'],
    ['<code>.target</code>', 'a group of units, a synchronisation point', 'multi-user.target'],
    ['<code>.mount</code>, <code>.automount</code>', 'a mounted file system (made from /etc/fstab lines too)', 'home.mount'],
    ['<code>.path</code>', 'starts a service when a file or folder changes', 'cups.path']])}
<p>Most often you will have to do with <code>.service</code>. A <code>.timer</code> you know from the chapter on scheduling. The <code>.socket</code> is interesting: systemd itself opens the door and waits, and only when somebody knocks does it wake the service. So a service that is needed twice a day does not have to stand around all day long.</p>
{table(['Folder', 'Holds', 'Priority'], [
    ['<code>/etc/systemd/system</code>', 'your own units and overrides', 'highest'],
    ['<code>/run/systemd/system</code>', 'units created at run time', 'middle'],
    ['<code>/usr/lib/systemd/system</code>', 'units installed by packages. Never edit these, upgrades overwrite them', 'lowest']])}
<p>There are three drawers, and the order is important. In <code>/usr/lib/systemd/system</code> lie the cards that came with the packages. Do not write on them. At the next update they are exchanged, and your notes are gone. In <code>/etc/systemd/system</code> lie yours, and they take precedence. With <code>systemctl edit nginx</code> you put a small slip on top of the card: &ldquo;as before, but with this difference&rdquo;. The original remains untouched, and when it is renewed, your slip still applies.</p>
{run('Real unit files: a service and the timer that starts it', """cat /lib/systemd/system/apt-daily.service
cat /lib/systemd/system/apt-daily.timer
systemctl --root=/ list-unit-files --type=timer --no-pager | head -5""", note='The service is Type=oneshot, a job that runs and ends. Its timer fires at 06:00 and 18:00 with a random delay of up to 12 hours, and Persistent=true catches up after downtime. The [Install] section says which target pulls the unit in when it is enabled.')}
<p>This is a real card, and you can read it. <code>Description</code> says what it is. <code>ConditionACPower=true</code> says: only if it is plugged in and not running on battery. <code>After</code> says what should have been before it. <code>ExecStart</code> is the actual command. All very down to earth.</p>
<p>One difference matters here, and even experienced people confuse it. <code>After=</code> is only about the order: if both start, then this one later. It does not mean that the other one starts at all. For that you need <code>Wants=</code> or <code>Requires=</code>. &ldquo;I come after Paul&rdquo; does not mean that Paul has been invited.</p>
{run('Check a unit file before you use it', """printf '[Unit]\\nDescription=Hello web demo\\nAfter=network.target\\n\\n[Service]\\nExecStart=/usr/bin/python3 -m http.server 8080\\nRestart=on-failure\\n\\n[Install]\\nWantedBy=multi-user.target\\n' > hello.service
systemd-analyze verify ./hello.service && echo "hello.service looks fine"
printf '[Service]\\nExecStart=/usr/bin/python3 -m http.server 8080\\nRestrat=always\\n' > typo.service
systemd-analyze verify ./typo.service""", note='systemd-analyze verify found the misspelled key Restrat. systemd itself only logs such a line and ignores it, so the service would quietly run without the restart rule.')}
<p>In the last example somebody typed <code>Restrat</code> instead of <code>Restart</code>. systemd does not stop because of this. It writes a line in the log and ignores the entry. The service runs. It is only that it does not get up again after a crash, and you notice that on the first night on which it matters. With <code>systemd-analyze verify</code> you find such things beforehand.</p>
<h3>Reading a card aloud</h3>
<p>You will meet cards by other people far more often than you will write your own. Go through them with three questions. What is started? Look at <code>ExecStart</code>. As whom? Look at <code>User</code>. If there is nothing there, it is root. And what happens if it dies? Look at <code>Restart</code>. If there is nothing there, nothing happens, it stays lying where it fell.</p>
<p>With <code>systemctl cat nginx</code> you get to see the card together with all the slips that somebody has stuck on it, each with the path of its file. This is better than searching for the file yourself. The file that you find might be the one that does not apply.</p>
{cmdtable([
    ('sudo systemctl edit NAME', 'Create a drop-in override in /etc/systemd/system/NAME.service.d/override.conf, without touching the package file', 'sudo systemctl edit nginx'),
    ('systemctl cat NAME', 'Show the unit file and all its drop-ins', 'systemctl cat nginx'),
    ('sudo systemctl daemon-reload', 'Make systemd read changed unit files', 'sudo systemctl daemon-reload'),
    ('systemctl list-dependencies TARGET', 'Show what a target pulls in', 'systemctl list-dependencies multi-user.target')])}
''', kw=['systemd unit', 'unit file', '.service', '.timer', '.socket', '.target', '/etc/systemd/system', '/usr/lib/systemd/system', 'drop-in', 'systemctl edit', 'systemd-analyze verify', 'daemon-reload', 'WantedBy'])

K.lesson('systemctl', 'Managing services with systemctl', f'''
<h3>Talking to the stage manager</h3>
<p>There is one command with which you speak to systemd, and its sentences are always built in the same way: <code>systemctl</code>, verb, name.</p>
{cmdtable([
    ('systemctl status NAME', 'State, main process, memory, and the last log lines', 'systemctl status ssh'),
    ('sudo systemctl start, stop, restart NAME', 'Start or stop now', 'sudo systemctl restart nginx'),
    ('sudo systemctl reload NAME', 'Re-read the configuration without stopping, if the service supports it', 'sudo systemctl reload nginx'),
    ('sudo systemctl enable, disable NAME', 'Start at boot, or not. Add --now to also start or stop it now', 'sudo systemctl enable --now nginx'),
    ('sudo systemctl mask, unmask NAME', 'Forbid any start, even by other units', 'sudo systemctl mask apache2'),
    ('systemctl is-active, is-enabled NAME', 'One word, for scripts', 'systemctl is-active --quiet nginx || echo down'),
    ('systemctl --failed', 'Units that failed', 'systemctl --failed'),
    ('systemctl list-units --type=service', 'Loaded services and their state', 'systemctl list-units --type=service --all')])}
{sample('Checking and controlling a service (the build container has no running systemd, so this output comes from the practice shell, which follows systemd 255)', """systemctl status nginx
systemctl stop nginx
sudo systemctl stop nginx
systemctl is-active nginx
sudo systemctl start nginx
systemctl is-active nginx
systemctl --failed""", out=["""● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/usr/lib/systemd/system/nginx.service; enabled; preset: enabled)
     Active: active (running) since Mon 2026-11-23 08:30:00 UTC; 1h 1min ago
       Docs: man:nginx(8)
   Main PID: 905 (nginx)
      Tasks: 2 (limit: 4558)
     Memory: 2.8M
        CPU: 21ms
     CGroup: /system.slice/nginx.service
             ├─905 "nginx: master process /usr/sbin/nginx"
             └─1200 "nginx: worker process"

Nov 23 08:30:00 brainy systemd[1]: Starting nginx.service - A high performance web server and a reverse proxy server...
Nov 23 08:30:00 brainy systemd[1]: Started nginx.service - A high performance web server and a reverse proxy server.""",
    "Failed to stop nginx.service: Interactive authentication required.", "", "inactive", "", "active",
    """  UNIT           LOAD   ACTIVE SUB     DESCRIPTION
● backup.service loaded failed failed  Nightly backup

Legend: LOAD   → Reflects whether the unit definition was properly loaded.
        ACTIVE → The high-level unit activation state, i.e. generalization of SUB.
        SUB    → The low-level unit activation state, values depend on unit type.

1 loaded units listed."""], note='The Loaded line says where the unit file is, whether it starts at boot (enabled) and what the vendor preset is. Active says the state and since when. Changing a service needs root, so the first stop was refused. systemctl --failed found a backup job that failed during the night.')}
<p>Learn to read the output of <code>status</code>, since you will see it more often than any other when you look after servers. Three lines tell you nearly everything.</p>
<p>Loaded says where the card lies, and then <code>enabled</code> or <code>disabled</code>: whether it is called up automatically at the next start. Active says how things are now, and since when. If it says &ldquo;since 2 minutes ago&rdquo; there although nobody has touched it, then it has crashed and got up again. And right at the bottom are the last lines of the log. Often the solution is already there, and people have overlooked it because they were only looking at the red dot.</p>
{note('enable and start are different. enable only creates a link so the unit starts at the next boot. start runs it now. A new service usually needs both, which is what enable --now does.', 'warn')}
<p>This distinction is the one that people trip over most. <code>start</code> means: now. <code>enable</code> means: from the next time on, by itself. They do not know about each other. A service that you have started but not enabled runs wonderfully, for months, until somebody restarts the computer. Then it is gone, and nobody knows why. <code>enable --now</code> does both.</p>
<p><code>reload</code> and <code>restart</code> differ in the same quiet way. With reload the service reads its settings anew and goes on working, without anybody being thrown out. With restart it is ended and started again, and whoever was connected at that moment notices it. If a service can do reload, take that.</p>
<p>And <code>mask</code> is the padlock. A masked service cannot be started even by mistake.</p>
''', kw=['systemctl status', 'systemctl start', 'systemctl stop', 'systemctl restart', 'systemctl reload', 'systemctl enable', 'enable --now', 'systemctl disable', 'systemctl mask', 'is-active', 'is-enabled', 'systemctl --failed', 'list-units'])

K.lesson('write', 'Writing your own service', f'''
<h3>Your own card</h3>
<p>You have written a small program that is to run on the server all the time. The first solution that occurs to everybody is: sign in, start it, put an <code>&amp;</code> behind it, sign out. That works until the first crash or the first restart. With a card of your own you have a stage manager who looks after it day and night, and it takes fifteen lines.</p>
{shape('/etc/systemd/system/myapp.service', """[Unit]
Description=My web app
After=network-online.target
Wants=network-online.target

[Service]
User=myapp                       # never run an app as root
WorkingDirectory=/srv/myapp
Environment=PORT=8080
ExecStart=/srv/myapp/venv/bin/python app.py
Restart=on-failure               # start it again if it crashes
RestartSec=5
NoNewPrivileges=yes              # sandboxing, see systemd.exec(5)
ProtectSystem=full
PrivateTmp=yes

[Install]
WantedBy=multi-user.target""", note='ExecStart needs a full path. The program must stay in the foreground, because systemd watches that process. Do not use & or nohup here.')}
<p>Three sections, three questions. <code>[Unit]</code>: what is it, and what does it need beforehand. <code>[Service]</code>: how is it run. <code>[Install]</code>: which state does it belong to, so that with <code>enable</code> it is known where to hang it.</p>
<p>Now to the lines that matter. <code>User=myapp</code>: never let a program of your own run as root. <code>ExecStart</code> needs the full path. <code>Restart=on-failure</code> with <code>RestartSec=5</code>: if it falls over, wait five seconds and stand it up again. Without the waiting it might fall over a hundred times a second. And the three lines at the end are a fence round it, which costs you nothing. It may not get any new rights, it sees the system folders only as read-only, and it has a <code>/tmp</code> of its own.</p>
<p>There is one thing that surprises many people: the program must not go into the background. No <code>&amp;</code>, no <code>nohup</code>. systemd wants to hold its hand. If it runs away into the background, systemd sees that the hand is empty, and thinks it is finished.</p>
{table(['Setting', 'Effect'], [
    ['<code>Type=simple</code> (default)', 'the program in ExecStart is the service itself'],
    ['<code>Type=oneshot</code>', 'a job that runs and ends, such as a backup started by a timer'],
    ['<code>Type=forking</code>', 'old style daemons that fork into the background, such as nginx'],
    ['<code>Restart=on-failure</code>, <code>always</code>', 'restart after a crash or a non-zero exit, or after any exit'],
    ['<code>EnvironmentFile=/etc/myapp.env</code>', 'read KEY=value lines, keeps secrets out of the unit file'],
    ['<code>ProtectHome=yes</code>, <code>ProtectSystem=strict</code>', 'hide /home, make the whole file system read-only for the service'],
    ['<code>DynamicUser=yes</code>', 'run as a temporary user that exists only while the service runs']])}
{steps('From unit file to running service', [
    '<b>Write the unit.</b> Create the file in /etc/systemd/system with sudo, for example with <code>sudo systemctl edit --force --full myapp.service</code>.',
    '<b>Reload.</b> <code>sudo systemctl daemon-reload</code> makes systemd read it.',
    '<b>Enable and start.</b> <code>sudo systemctl enable --now myapp</code>.',
    '<b>Check.</b> <code>systemctl status myapp</code> and <code>journalctl -u myapp -f</code> to watch the log.',
    '<b>Change later.</b> Edit, then daemon-reload and restart. systemctl status warns when the file changed on disk without a reload.'])}
<p>Everybody forgets the second step sooner or later. You change the card, restart the service, and nothing is different. The stage manager has the old card in her head. <code>daemon-reload</code> means: please read the cards again.</p>
<p>What your program writes to its outputs, chutes 1 and 2, lands automatically in the journal. You do not need a log file of your own. <code>journalctl -u myapp -f</code> shows it to you live. The next chapter is about it.</p>
<h3>Secrets and settings</h3>
<p>Sooner or later your program needs a password for the database. The most obvious place would be a line <code>Environment=PASSWORD=...</code> on the card. Please do not do that. Everybody on the computer may read the cards, and <code>systemctl show</code> prints such lines out willingly. Put it in a file of its own instead, <code>/etc/myapp.env</code>, which belongs to root and which only root may read, and refer to it with <code>EnvironmentFile=/etc/myapp.env</code>. systemd reads it before it changes over to the user of the service. So the program receives the value, and nobody else sees the file.</p>
<p>It is the same as with the note in the hall in the chapter on the environment. What hangs there is read by everyone who walks past.</p>
<h3>A second example: the ticket machine at the rope ferry</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a village on the Elbe there is a small rope ferry, and beside the landing stage stands a machine for tickets. Inside is a Linux computer. The program was written by Henrik, a retired engineer, and it works well. Only once every two weeks does it get stuck. Then somebody has to unlock the box and pull the plug out.</p>
<p>At first Henrik looks for the mistake in the program. It is a stubborn one, something with the card reader. While he is searching, the ferry still has to run. So he writes a card for systemd. <code>Restart=always</code>, <code>RestartSec=3</code>. When the program crashes, it is there again after three seconds. The skipper no longer notices it.</p>
<p>But the machine sometimes does not crash, it freezes. For systemd it is then still running. For this case there is <code>WatchdogSec=30</code>. The program has to give a sign of life every thirty seconds. If the sign does not come, systemd restarts it. This is a line on the card and a line in the program.</p>
<p>And then he makes one more decision on which it depends whether all this is a repair or merely a disguise. He counts. Every morning a timer sends him the number of restarts. In the first week it is four, always shortly after a payment with a foreign card. With this he finds the real mistake. After that the number is zero, and the card with the restart stays all the same. A belt is not taken off merely because one has not had an accident for a while.</p>
''', kw=['write systemd service', 'ExecStart', 'Type=simple', 'Type=oneshot', 'Type=forking', 'Restart=on-failure', 'User=', 'EnvironmentFile', 'ProtectSystem', 'PrivateTmp', 'DynamicUser', 'network-online.target', 'custom service'])

K.lesson('practice', 'Practice: fix and add services in the practice shell', f'''
<h3>Your turn</h3>
<p>On the practice computer a backup failed last night. Go about it like an administrator: first ask what has failed, then read why, and only then touch something. After that you set up a service of your own.</p>
{lab('Find the failure, then run your own service', [
    ('List the units that failed.', 'systemctl --failed', [{'out': 'backup.service'}]),
    ('Read the error lines of the backup unit from the journal (it needs root).', 'sudo journalctl -u backup -p err', [{'out': 'No such file or directory'}]),
    ('Restart nginx.', 'sudo systemctl restart nginx', [{'cmd': r'systemctl\s+restart\s+nginx'}, {'code': 0}]),
    ('Write a script heartbeat.sh that runs date and sleep 60 in a loop, and make it executable.', """printf '#!/bin/bash\\nwhile true; do date; sleep 60; done\\n' > heartbeat.sh && chmod +x heartbeat.sh""", [{'mode': ['heartbeat.sh', '755']}]),
    ('Write /etc/systemd/system/heartbeat.service that runs /home/learner/heartbeat.sh as the user learner and is wanted by multi-user.target.', """printf '[Unit]\\nDescription=Heartbeat demo\\n\\n[Service]\\nExecStart=/home/learner/heartbeat.sh\\nUser=learner\\nRestart=on-failure\\n\\n[Install]\\nWantedBy=multi-user.target\\n' | sudo tee /etc/systemd/system/heartbeat.service""", [{'has': ['/etc/systemd/system/heartbeat.service', 'ExecStart=/home/learner/heartbeat.sh']}]),
    ('Tell systemd to read unit files again.', 'sudo systemctl daemon-reload', [{'cmd': r'systemctl\s+daemon-reload'}]),
    ('Enable the service and start it now, in one command.', 'sudo systemctl enable --now heartbeat', [{'exists': '/etc/systemd/system/multi-user.target.wants/heartbeat.service', 'type': 'l'}]),
    ('Check that it runs.', 'systemctl is-active heartbeat', [{'out': '^active$'}])])}
''', kw=['systemctl practice', 'service lab', 'journalctl practice', 'enable --now practice', 'failed unit practice'])

K.lesson('levels', 'Boot and services from school to research', f'''
<h3>Why it starts so quickly</h3>
<p>In former times the services were started one after another, in the order of their numbers: S10, S20, S30. Each waited for the one before it, even if it had nothing to do with it. A server took three minutes. systemd looks at the cards, sees who really needs whom, and starts everything else at the same time. It is like in the theatre: sound and light can set up beside one another. This was the main reason for the change, and at the time there was a bitter argument about it. The last remains of the old way are disappearing just now. systemd 259, which is in Ubuntu 26.04, is announced as the last version that still understands the old start scripts.</p>
<p>If a start takes a long time, do not guess. <code>systemd-analyze blame</code> lists who needed how long, and <code>systemd-analyze critical-chain</code> shows the chain on which everything else waited. The second is the more important one. Something that takes 20 seconds but on which nobody is waiting does no harm.</p>
{ladder(
    '<p>A computer starts in stages: firmware, boot loader, kernel, then systemd, which starts the services. systemctl status, start, stop and enable control services.</p>',
    '<p>Order and requirement are different things: After= only orders, Wants= and Requires= pull units in. Use network-online.target only when a service really needs a working network at start. <code>systemd-analyze blame</code> and <code>systemd-analyze critical-chain</code> show what slows the boot. Socket activation starts a service on its first connection.</p>',
    '<p>systemd puts each service in its own cgroup, so it can limit memory and CPU (MemoryMax=, CPUQuota=) and always kill every process of a service. <code>systemd-analyze security NAME</code> scores a unit’s sandbox. Secure Boot checks signatures from the firmware through the boot loader to the kernel, and measured boot records hashes in the TPM so disk keys unlock only on an untouched system.</p>',
    '<p>Init systems are a long-running debate: SysV init scripts ran one after another, Upstart reacted to events, and systemd uses dependencies and parallel start-up. Research and industry work on unified kernel images, which bundle kernel, initramfs and command line into one signed UEFI file, and on fast boot for containers and micro-VMs such as Firecracker, which start a kernel in about a hundred milliseconds.</p>')}
{scene('the server that waited 90 seconds', '<p>After a reboot a web server took two minutes to come up. <code>systemd-analyze critical-chain</code> showed a mount of a network share waiting 90 seconds for a server that had been retired. The fix added <code>nofail</code> and <code>x-systemd.mount-timeout=10</code> to the fstab line, and the boot went back to 14 seconds. The team now checks <code>systemctl --failed</code> and the boot time after every kernel update.</p>')}
<h3>One group for everything that belongs together</h3>
<p>When a service starts, it often starts helpers, and these start helpers of their own. In former times it was difficult to get rid of all of them again. Somebody always stayed behind. systemd puts every service into a control group of its own, like a class on a school trip with yellow caps. Whoever is started by somebody with a yellow cap gets one too. When the service is stopped, everyone with a yellow cap has to go, no matter who their parents were.</p>
<p>And because the group is known, you can also give it limits: <code>MemoryMax=500M</code> or <code>CPUQuota=50%</code> as one more line on the card. If the program goes mad, it goes mad inside its fence, and the rest of the computer does not notice anything. Containers are built on the same foundation. In the last section of this course you will look at it from below.</p>
<h3>A wrong belief: if it says &ldquo;active (running)&rdquo;, it works</h3>
<p>This only says that a process is there. It does not say that it is doing something sensible. A web server can be running and give everyone an error page. A database can be running and accept no connections. So for services that matter, test from the outside, as a visitor would: call up a page, ask a question, look at the answer. The green dot is the light in the window. It shows that somebody is at home, not that anybody opens the door.</p>
<h3>What you should take with you</h3>
<ul><li>Firmware, boot loader, kernel, initramfs, systemd. What is on the screen tells you who was the last one at work.</li><li>A unit is a card for one task. Yours lie in <code>/etc/systemd/system</code>, and packages have theirs elsewhere.</li><li><code>start</code> is now, <code>enable</code> is at the next boot. <code>enable --now</code> does both.</li><li>After every change to a card: <code>daemon-reload</code>, then <code>restart</code>.</li><li><code>After</code> arranges the order, <code>Wants</code> and <code>Requires</code> fetch the other one.</li><li><code>Restart=on-failure</code>, a user of its own, and a fence round it belong on every card of your own.</li></ul>
<p>Something for today: type <code>systemctl --failed</code>. On many computers something stands there that nobody has noticed for months. If there is something, read with <code>systemctl status</code> why. If there is nothing, type <code>systemd-analyze</code> and then <code>systemd-analyze blame | head</code>, and find out what your computer spends the most time on in the morning.</p>
''', kw=['After vs Wants', 'Requires', 'systemd-analyze blame', 'critical-chain', 'socket activation', 'cgroups', 'MemoryMax', 'systemd-analyze security', 'Secure Boot', 'measured boot', 'TPM', 'SysV init', 'unified kernel image', 'Firecracker'])

K.quiz('e', 'Which program runs as process 1 on most Linux systems today?', ['bash', 'systemd', 'grub', 'sshd'], 1, 'The service manager.', 'systemd is PID 1.')
K.quiz('e', 'Which command shows whether the nginx service runs?', ['systemctl status nginx', 'ps nginx', 'service list', 'nginx --status'], 0, 'status.', 'systemctl status NAME.')
K.quiz('e', 'Which boot loader do most Linux systems use?', ['NTLDR', 'GRUB', 'systemd', 'BIOS'], 1, 'Grand Unified.', 'GRUB loads the kernel.')
K.quiz('e', 'Which command makes a service start at every boot?', ['systemctl start', 'systemctl enable', 'systemctl reload', 'systemctl status'], 1, 'Enable.', 'enable creates the boot link.')
K.quiz('m', 'What is the initramfs for?', ['Storing user files', 'Loading the drivers needed to mount the real root disk', 'Showing the boot menu', 'Running cron'], 1, 'Early root.', 'It is a small root in memory.')
K.quiz('m', 'Which target is the usual default on a server?', ['graphical.target', 'multi-user.target', 'rescue.target', 'poweroff.target'], 1, 'No desktop.', 'multi-user is runlevel 3.')
K.quiz('m', 'Where should your own unit files go?', ['/usr/lib/systemd/system', '/etc/systemd/system', '/home/units', '/var/systemd'], 1, 'etc.', '/etc wins over /usr/lib.')
K.quiz('m', 'What must you run after editing a unit file?', ['sudo reboot', 'sudo systemctl daemon-reload', 'sudo update-grub', 'nothing'], 1, 'Reload.', 'daemon-reload re-reads unit files.')
K.quiz('m', 'What does systemctl mask do?', ['Hides the log', 'Forbids any start of the unit', 'Encrypts the unit', 'Disables logging'], 1, 'Stronger than disable.', 'It links the unit to /dev/null.')
K.quiz('h', 'Why should a program in ExecStart not end with &?', ['It is slower', 'systemd watches the foreground process, and & makes it exit at once', 'It is a syntax error in bash', 'It disables logging'], 1, 'Foreground.', 'The main process must keep running.')
K.quiz('h', 'A unit has After=db.service but no Wants=. If db.service is not started, what happens?', ['The unit waits forever', 'The unit starts without db, After only orders', 'Boot fails', 'db is started automatically'], 1, 'Order only.', 'Wants or Requires pull units in.')
K.quiz('h', 'Which file do you edit to change the kernel command line permanently on Debian?', ['/boot/grub/grub.cfg', '/etc/default/grub, then update-grub', '/proc/cmdline', '/etc/fstab'], 1, 'Generated file.', 'grub.cfg is generated from /etc/default/grub.')
K.quiz('h', 'A disk in /etc/fstab is missing at boot. What keeps the boot from dropping to emergency mode?', ['The option nofail', 'The option ro', 'Removing the UUID', 'mask local-fs.target'], 0, 'No fail.', 'nofail lets the boot go on.')
K.quiz('x', 'Which command scores how well a service is sandboxed?', ['systemd-analyze blame', 'systemd-analyze security', 'systemctl status', 'journalctl -p'], 1, 'Security.', 'systemd-analyze security NAME.')

K.calc('e', 'How many old runlevels map to multi-user.target on Ubuntu?', '3', 'Count them.', ['runlevel2, runlevel3 and runlevel4.', 'All three link to multi-user.target.', eq('3')], check=3)
K.calc('e', 'A service has Restart=on-failure and RestartSec=5. It crashes at 10:00:00. At how many seconds past 10:00 does it start again?', '5', 'Wait, then start.', ['systemd waits RestartSec.', '0 + 5.', eq('10:00:05')], check=5)
K.calc('m', 'apt-daily.timer fires at 06:00 with RandomizedDelaySec=12h. What is the latest hour it can start?', '18', 'Add up to 12 hours.', ['Planned at 06:00.', 'Plus at most 12 h.', eq('06 + 12 = 18')], check=18)
K.calc('m', 'A boot took 2 s in firmware, 1 s in GRUB, 3 s in the kernel and 8 s in user space. How many seconds in total?', '14', 'Add the stages.', ['2 + 1 + 3.', 'Plus 8 for systemd.', eq('14 s')], check=14)
K.calc('h', 'A service sets MemoryMax=512M and uses 384M. How many MB more may it use?', '128', 'Subtract.', ['The limit is 512.', '512 − 384.', eq('128 MB')], check=128)
K.calc('h', 'systemctl is-active prints inactive. Which exit status does it return?', '3', 'Not 0.', ['0 means active.', 'inactive gives 3, as LSB status codes say.', eq('3')], check=3)

K.must('Boot order', 'Firmware (UEFI or BIOS), GRUB, kernel, initramfs, systemd as PID 1, targets, login.')
K.must('Targets', 'multi-user.target for servers, graphical.target for desktops, rescue and emergency for repairs.')
K.must('Unit files', '/usr/lib/systemd/system from packages, /etc/systemd/system yours and stronger. systemctl edit for overrides, daemon-reload after changes.')
K.must('systemctl', 'status, start, stop, restart, reload, enable --now, disable, mask, is-active, --failed.')
K.must('Your service', 'Full path in ExecStart, stays in the foreground, User=, Restart=on-failure, WantedBy=multi-user.target, sandbox options.')

T = K.topic(
    slug='boot-systemd', topic='boot-systemd',
    step=(2, 'Boot, services and logs', 'lx-admin-2', 'Follow the boot from firmware to login, manage services with systemd, and read the logs to find out what went wrong.', 'Intermediate'),
    title='Boot and services: GRUB, systemd and systemctl', short='Boot and systemd', badge='2.1', minutes=55, added='2026-11-23',
    lead='Follow a Linux machine from the power button to the login prompt, read unit files, control services with systemctl, and write your own service with restarts and a sandbox.',
    desc='Firmware, GRUB and /etc/default/grub, the kernel and initramfs, systemd as PID 1, targets and runlevels, rescue and emergency mode, unit types, unit file folders and drop-ins, systemd-analyze verify, systemctl status, start, stop, restart, reload, enable, disable, mask, is-active and --failed, and writing a service with User=, Restart= and sandboxing.',
    summary='The boot stages, targets, unit files, systemctl, and writing your own service.',
    keywords=['boot', 'GRUB', 'initramfs', 'systemd', 'systemctl', 'unit file', 'target', 'service', 'enable', 'daemon-reload'],
    recap='<p>A machine boots through firmware, GRUB, the kernel and the initramfs to systemd, which starts units until the default target. Unit files live in /usr/lib/systemd/system and, stronger, /etc/systemd/system. systemctl starts, stops, enables and inspects services, and your own services need a foreground ExecStart, a user and a restart rule.</p>')
