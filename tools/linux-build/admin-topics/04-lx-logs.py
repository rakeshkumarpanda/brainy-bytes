# System administration 2.2: logs and health checks. The systemd journal and journalctl (-u, -p, -b, -k, --since,
# --until, -g, -f, -o, _COMM=, --disk-usage, --vacuum-size), syslog priorities, rsyslog text files in /var/log,
# auth.log, dpkg.log and apt history, logger, reading logs with grep, awk, sort and uniq, logrotate, dmesg and the OOM
# killer, uptime and load average, free, df and df -i, vmstat. Sources: journalctl(1), journald.conf(5),
# systemd.journal-fields(7), logger(1), rsyslog.conf(5), logrotate(8), dmesg(1), uptime(1), free(1), df(1),
# vmstat(8), proc(5) for /proc/loadavg and /proc/meminfo, RFC 5424 for the severity levels.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('where', 'Where Linux keeps its logs', f'''
<h3>The ship&rsquo;s log</h3>
<p>On every ship there is a book in which the watch writes down what happens. &ldquo;04.10, wind freshens. 04.35, light to starboard, fishing boat. 05.02, pump two switched on by itself.&rdquo; Most of it is never read by anybody. But when at noon somebody asks why there is water in the hold, they open the book and leaf back to five o&rsquo;clock. The entry had been standing there for seven hours. It was only that nobody had been looking for it.</p>
<p>On a Linux computer hundreds of programs write such entries, day and night. The logbook is called the log. Anyone who looks after computers spends a surprising part of their life reading in it, and the difference between a beginner and an experienced person often consists only in this: the beginner tries things out, the experienced person first reads what is written there.</p>
<p>There are two books side by side, and that is confusing at first. The older ones are simple text files in the folder <code>/var/log</code>. The newer one is the journal of systemd. It is not a text file but a small database, and you read it with the command <code>journalctl</code>.</p>
{table(['Log', 'Holds', 'Read with'], [
    ['the journal (/var/log/journal, or /run/log/journal until the next boot)', 'everything systemd units, the kernel and programs report', '<code>journalctl</code>'],
    ['<code>/var/log/syslog</code> (Debian, Ubuntu), <code>/var/log/messages</code> (RHEL)', 'general system messages, copied from the journal by rsyslog', '<code>less</code>, <code>tail -f</code>, <code>grep</code>'],
    ['<code>/var/log/auth.log</code>, <code>/var/log/secure</code> (RHEL)', 'logins, ssh, sudo, failed passwords', 'root or the adm group'],
    ['<code>/var/log/kern.log</code>, <code>dmesg</code>', 'kernel messages: hardware, drivers, out of memory', '<code>sudo dmesg -T</code>'],
    ['<code>/var/log/dpkg.log</code>, <code>/var/log/apt/history.log</code>', 'every package installed, upgraded or removed', '<code>grep</code>'],
    ['<code>/var/log/nginx/</code>, <code>/var/log/postgresql/</code>', 'logs of single applications', 'the application’s own format']])}
<p>As a rough rule: what a service or the kernel says stands in the journal. What a large application writes about its own work, a web server about its visitors for instance, usually stands in a file of its own in <code>/var/log</code>. If you do not know where, ask the journal first.</p>
{table(['Priority', 'Number', 'Meaning'], [
    ['emerg', '0', 'the system is unusable'], ['alert', '1', 'act at once'], ['crit', '2', 'critical failure'], ['err', '3', 'error'],
    ['warning', '4', 'something may go wrong'], ['notice', '5', 'normal but worth noting'], ['info', '6', 'information'], ['debug', '7', 'details for developers']])}
<p>Every entry can have a weight, from 0 to 7. And here it goes the other way round from what one would expect: the smaller the number, the worse. 0 means the ship is sinking. 7 means that somebody has noted down how often they blinked. In daily life you need one border, and it lies at 3, <code>err</code>. &ldquo;Show me everything that is at least an error&rdquo; is often the best first question.</p>
{play('lx-journal')}
<p>In the animation each filter is put in one after another, and beside it you see how many lines are left. Pay attention to how few you need. From the noise of a whole night four or five lines remain, and in them is the whole story.</p>
{run('Text logs on a real Ubuntu system', """ls /var/log | head -12
ls -l /var/log/apt/
grep ' install ' /var/log/dpkg.log | tail -3
grep -A3 '^Start-Date' /var/log/apt/history.log | tail -4""", note='Not every program writes here: this container has no rsyslog, so there is no syslog or auth.log file, and the journal holds those messages instead. term.log belongs to the group adm, the usual group for reading logs. dpkg.log and history.log show exactly what changed and when, which is the first place to look after an update breaks something.')}
<p>Look at the packages log at the end. It tells you the hour, the minute and the second in which something was installed or removed, and even the command with which it was done. If something stopped working at 05.26, and at 05.25 somebody installed something, then you do not have to be a detective.</p>
<p>A small detail in the file list: <code>term.log</code> may be read only by root and by the group <code>adm</code>. In logs there stand names, addresses and sometimes things that somebody typed into the wrong field by mistake. Many people type their password where the user name should be. That is then in the log. So logs are not for everybody.</p>
''', kw=['logs', '/var/log', 'systemd journal', 'journald', 'rsyslog', 'syslog', 'auth.log', '/var/log/secure', 'kern.log', 'dpkg.log', 'apt history.log', 'log priority', 'adm group'])

K.lesson('journalctl', 'Searching the journal with journalctl', f'''
<h3>The question to the archivist</h3>
<p>You go to a town archive and say: &ldquo;I am looking for something.&rdquo; The archivist looks at you kindly and waits. You say: &ldquo;From the spring of 1962.&rdquo; She already goes to a shelf. &ldquo;About the bridge.&rdquo; Now she pulls out a drawer. &ldquo;Only the complaints.&rdquo; She puts three sheets in front of you.</p>
<p><code>journalctl</code> is this archivist. Without a question she brings you everything, and that is hundreds of thousands of lines. With every condition it becomes less.</p>
{cmdtable([
    ('journalctl -u NAME', 'Messages of one unit', 'journalctl -u nginx'),
    ('journalctl -p err', 'Priority err and worse', 'journalctl -p err -b'),
    ('journalctl -b, -b -1', 'This boot, the previous boot (needs a persistent journal)', 'journalctl -b -1 -p warning'),
    ('journalctl --since, --until', 'A time window: today, yesterday, "2026-11-23 09:00", "2 hours ago"', 'journalctl --since "1 hour ago"'),
    ('journalctl -f', 'Follow new messages as they come, like tail -f', 'journalctl -fu nginx'),
    ('journalctl -k', 'Kernel messages only', 'journalctl -k -b'),
    ('journalctl -g PATTERN', 'Messages that match a regular expression', 'journalctl -u ssh -g "Failed password"'),
    ('journalctl _COMM=NAME, -t TAG', 'By program name, by syslog tag', 'journalctl _COMM=sudo'),
    ('journalctl -o json-pretty', 'Show every stored field of each entry', 'journalctl -u ssh -n 1 -o json-pretty'),
    ('journalctl --disk-usage, --vacuum-size=500M', 'Space used, and shrink it', 'sudo journalctl --vacuum-time=30d')])}
<p>Remember four of them, and you will get through ninety per cent of all cases. Who: <code>-u nginx</code>. How bad: <code>-p err</code>. When: <code>--since "1 hour ago"</code>. And live: <code>-f</code>, to look over the shoulder of whoever is writing at the moment. All of them can be combined: <code>journalctl -u nginx -p err --since today</code>.</p>
<p>A fifth is worth gold after a crash. <code>-b -1</code> means &ldquo;the last time before this one&rdquo;, the previous start of the computer. The computer hung last night, and somebody switched it off and on again. What happened directly beforehand is at the end of <code>journalctl -b -1</code>. Use <code>-e</code> with it to jump straight to the end.</p>
{sample('Narrowing the journal down (the build container has no running journald, so this output comes from the practice shell)', """journalctl -u backup
sudo journalctl -p err --since today
sudo journalctl -u ssh -g accepted
sudo journalctl _COMM=sudo""", out=["""Hint: You are currently not seeing messages from other users and the system.
      Users in groups 'adm', 'systemd-journal' can see all messages.
      Pass -q to turn off this notice.
-- No entries --""", """Nov 23 02:30:04 brainy backup.sh[4711]: rsync: [Receiver] mkdir "/mnt/backup/home" failed: No such file or directory (2)
Nov 23 02:30:04 brainy backup.sh[4711]: rsync error: error in file IO (code 11) at main.c(791) [Receiver=3.2.7]
Nov 23 02:30:05 brainy systemd[1]: Failed to start backup.service - Nightly backup.
Nov 23 08:50:00 brainy sudo:     asha : 3 incorrect password attempts ; TTY=pts/1 ; PWD=/home/asha ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow
Nov 23 09:26:00 brainy kernel: Out of memory: Killed process 2261 (java) total-vm:4194304kB, anon-rss:3145728kB, file-rss:0kB, shmem-rss:0kB, UID:1001 pgtables:6400kB oom_score_adj:0""",
    "Nov 23 07:20:00 brainy sshd[3402]: Accepted publickey for learner from 192.0.2.10 port 51515 ssh2: ED25519 SHA256:q2Y7v8dHkP0e3m1t5JZpLr4a9GxT6cUoWbNfK1sQe8A",
    """Nov 23 08:05:00 brainy sudo:  learner : TTY=pts/0 ; PWD=/home/learner ; USER=root ; COMMAND=/usr/bin/apt update
Nov 23 08:06:00 brainy sudo:  learner : TTY=pts/0 ; PWD=/home/learner ; USER=root ; COMMAND=/usr/bin/systemctl restart nginx
Nov 23 08:50:00 brainy sudo:     asha : 3 incorrect password attempts ; TTY=pts/1 ; PWD=/home/asha ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow"""], note='A normal user sees only their own messages. One filter on priority found a failed backup, a user who typed the sudo password wrong three times, and a program killed because memory ran out. Every line of the journal has a time, the host, the program with its process ID, and the message.')}
<p>In this example there is a complete night on a few lines. Let us read it like the officer who takes over the watch in the morning.</p>
<p>At 02.30 the backup failed. The reason stands there: a folder does not exist, <code>/mnt/backup/home</code>. So probably the backup disk was not mounted. At 08.50 somebody typed the sudo password wrongly three times, and wanted to read a file that is none of their business. That may be harmless, but one asks. At 09.26 the memory ran out, and the kernel ended the largest program, a <code>java</code>. If somebody complains this morning that the shop is not working, then you already know why before they have finished their sentence.</p>
<p>Three entirely different problems, found with one command and one filter. That is the reason why you begin with <code>-p err</code>.</p>
{note('On some systems the journal lives only in memory (/run/log/journal) and is lost at reboot. Create /var/log/journal, or set Storage=persistent in /etc/systemd/journald.conf, to keep it, so that journalctl -b -1 can show why the last boot crashed.')}
<p>This note describes a trap that you only notice when it is too late. On some systems the journal is only in the memory. When the computer crashes, the logbook goes down with it. So check today, and not on the day of the crash, whether there is a folder <code>/var/log/journal</code>.</p>
''', kw=['journalctl', 'journalctl -u', 'journalctl -p err', 'journalctl -b', 'journalctl --since', 'journalctl -f', 'journalctl -k', 'journalctl -g', '_COMM', 'persistent journal', 'journald.conf', 'vacuum'])

K.lesson('text', 'Reading text logs with grep, awk and friends', f'''
<h3>Counting instead of reading</h3>
<p>Someone who reads a log from top to bottom gets tired and overlooks precisely the important line. The better way is to put questions to it, one after another. For this you already have everything: <code>grep</code>, <code>awk</code>, <code>sort</code>, <code>uniq -c</code>.</p>
<p>Let us take a real question. Every computer that can be reached from the internet is being tried out constantly by strangers. Programs go from door to door and press down the handle: is <code>admin</code> with the password <code>admin</code> open here. That is not personal. It is like the weather. But you want to know how strong the wind is.</p>
{run('Count failed ssh logins by address', """cat > auth-sample.log <<'EOF'
Nov 23 06:30:00 web1 sshd[3100]: Invalid user admin from 203.0.113.7 port 40000
Nov 23 06:30:02 web1 sshd[3100]: Failed password for invalid user admin from 203.0.113.7 port 40000 ssh2
Nov 23 06:36:28 web1 sshd[3107]: Failed password for root from 198.51.100.23 port 40211 ssh2
Nov 23 06:42:54 web1 sshd[3114]: Failed password for root from 203.0.113.7 port 40422 ssh2
Nov 23 06:49:03 web1 sshd[3121]: Invalid user test from 192.0.2.200 port 40633
Nov 23 06:49:05 web1 sshd[3121]: Failed password for invalid user test from 192.0.2.200 port 40633 ssh2
Nov 23 06:55:29 web1 sshd[3128]: Failed password for root from 203.0.113.7 port 40844 ssh2
Nov 23 07:20:00 web1 sshd[3402]: Accepted publickey for learner from 192.0.2.10 port 51515 ssh2
EOF
grep -c 'Failed password' auth-sample.log
grep 'Failed password' auth-sample.log | grep -oE 'from [0-9.]+' | sort | uniq -c | sort -rn
grep 'Failed password' auth-sample.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn | head -1
grep -oE 'for (invalid user )?[a-z]+' auth-sample.log | awk '{print $NF}' | sort | uniq -c
awk '$3 >= "06:40:00" && $3 < "07:00:00"' auth-sample.log | wc -l
grep 'Accepted' auth-sample.log | awk '{print $3, $9, "from", $11}'""", note='The address is always the fourth field from the end of a Failed password line, so awk can pick it with $(NF-3) however long the line is. Comparing the time field as text works because the format has a fixed width. One address made most of the attempts, a typical sign of a password guessing robot.')}
<p>Go through the questions and pay attention to how one grows out of the other. How many attempts: 5. From where: three of them from the same address. Which names were tried: mostly root, then admin and test. No wonder, since every Linux has a root. When: four between twenty to seven and seven.</p>
<p>And then the most important, the one that many people forget: did anybody get in? <code>grep Accepted</code>. One, learner, with a key, from a different address. That was you yourself. So everything is all right. The five failures are noise. One &ldquo;Accepted&rdquo; from the wrong address would be an alarm.</p>
<p>In <code>$(NF-3)</code> you see something that experience teaches. The lines are of different length, since sometimes &ldquo;invalid user&rdquo; stands in the middle. Counted from the front, the address is therefore in different places. Counted from the end it is always in the fourth. If the front wobbles, count from the back.</p>
{cmdtable([
    ('tail -f FILE, less +F FILE', 'Watch a log grow', 'sudo tail -f /var/log/nginx/access.log'),
    ('zgrep, zcat', 'Search rotated logs that were compressed', 'zgrep "Failed password" /var/log/auth.log.2.gz'),
    ('logger -t TAG MESSAGE', 'Write your own line into the system log, for example from a script', 'logger -t backup -p user.err "disk full"'),
    ('lnav, goaccess', 'Extra tools: a log viewer and a web log report', 'lnav /var/log/syslog')])}
<p><code>logger</code> is the counterpart. With it your own scripts write in the logbook. A backup that writes &ldquo;finished, 4,210 files&rdquo; there every night is a backup about which you can later prove something.</p>
''', kw=['grep logs', 'awk logs', 'count failed logins', 'uniq -c', 'tail -f', 'zgrep', 'logger', 'log analysis', 'ssh brute force', 'NF-3'])

K.lesson('rotate', 'Keeping logs small with logrotate', f'''
<h3>The newspaper pile in the corridor</h3>
<p>If you never throw away newspapers, then one day you cannot get to the door. So you put the week&rsquo;s papers in a box, keep the last four boxes, and throw the fifth away.</p>
<p>Logs grow without stopping. A web server with many visitors easily writes a gigabyte a day. If nobody clears up, the disk is full at some point, and then strange things happen at every corner. The database can no longer write. Nobody can sign in. And the log says nothing about it, because there is no room for the entry.</p>
<p><code>logrotate</code> is the one who puts the papers in boxes. Every day the file is renamed, a new empty one is begun, the older ones are compressed, and the oldest is thrown away.</p>
{shape('A logrotate rule in /etc/logrotate.d/myapp', """/var/log/myapp/*.log {
    daily               # or weekly, monthly, or size 100M
    rotate 7            # keep 7 old files
    compress            # gzip old files
    delaycompress       # but leave the newest old file uncompressed
    missingok           # no error if the log is missing
    notifempty          # skip empty logs
    create 0640 myapp adm
    postrotate          # tell the program to reopen its log
        systemctl reload myapp
    endscript
}""", note='Many programs keep writing to the old file after a rename. postrotate makes them reopen the log, and copytruncate is the fallback for programs that cannot.')}
<p>Read it line by line. It is almost English. Every day, keep seven, compress, but not the newest, since perhaps somebody is still writing in it. If it is missing, no fuss. If it is empty, leave it alone.</p>
<p>The last part with <code>postrotate</code> answers a question that you may have asked yourself in the chapter on processes. A program that has opened a file writes to the open door and not to the name. If you rename the file, it calmly goes on writing in the renamed one. So it has to be told: please open it again. That is what happens here with <code>reload</code>.</p>
{run('logrotate at work, run as root', """apt-get install -y -qq logrotate >/dev/null 2>&1; logrotate --version | head -1
cd "$(mktemp -d)"
printf 'line 1\\nline 2\\n' > app.log
printf '%s/app.log {\\n    daily\\n    rotate 3\\n    compress\\n    delaycompress\\n    missingok\\n    notifempty\\n    create 0640 root adm\\n}\\n' "$PWD" > app.conf
logrotate -d -f -s state app.conf 2>&1 | grep -E '^(rotating log|  log needs)'
logrotate -s state -f app.conf && ls -l app.log*
echo "line 3" >> app.log
logrotate -s state -f app.conf && ls app.log*""", root=True, note='-d is a dry run that only explains what would happen, and -f forces a rotation now. The create line made a fresh, empty app.log with mode 640 for root and adm. After two rotations there is the fresh app.log, the newest old file app.log.1 kept plain because of delaycompress, and app.log.2.gz. The state file remembers when each log was last rotated.')}
<p>After the first round there is <code>app.log</code>, empty, and <code>app.log.1</code> with yesterday&rsquo;s content. After the second the older one has moved to <code>app.log.2.gz</code>. That is how the boxes move through the corridor, one place further each day, until they fall off at the end.</p>
<p><code>-d</code> is the dress rehearsal here too. It says what would happen and does nothing.</p>
<p>For the journal there is something of the same kind, only simpler. In <code>/etc/systemd/journald.conf</code> you write <code>SystemMaxUse=1G</code>, and it never becomes larger. It throws away the oldest by itself.</p>
''', kw=['logrotate', 'log rotation', '/etc/logrotate.d', 'rotate 7', 'compress', 'delaycompress', 'postrotate', 'copytruncate', 'logrotate -d', 'logrotate -f', 'disk full logs'])

K.lesson('health', 'Quick health checks: load, memory, disk and the kernel', f'''
<h3>The doctor&rsquo;s first minute</h3>
<p>If you come to a doctor&rsquo;s practice in an emergency, nobody begins with a blood count. In the first minute somebody measures your pulse, your temperature and your blood pressure. These three numbers do not say what you have. They say in which direction to look.</p>
<p>When a server is slow, there are also a few numbers that you look at first. It takes a minute, and always in the same order.</p>
{cmdtable([
    ('uptime', 'Time since boot and the load average over 1, 5 and 15 minutes', 'uptime'),
    ('nproc', 'Number of CPUs. Compare it with the load', 'nproc'),
    ('free -h', 'Memory and swap. Read the available column, not free', 'free -h'),
    ('df -h, df -i', 'Free space and free inodes per file system', 'df -h /var'),
    ('du -sh PATH, du -h --max-depth=1', 'What uses the space', 'sudo du -h --max-depth=1 /var | sort -h'),
    ('vmstat 1 5', 'Every second: running and blocked processes, swap, I/O, CPU', 'vmstat 1 5'),
    ('sudo dmesg -T', 'Kernel ring buffer with readable times: disk errors, USB, out of memory', 'sudo dmesg -T | tail')])}
{run('A one minute health check', """uptime
nproc
cat /proc/loadavg
free -h
df -h / | tail -1
df -i / | tail -1
vmstat 1 3""", note='A load average below the number of CPUs means the CPUs keep up. In free, buff/cache is memory the kernel lends to the file cache and gives back when programs need it, so available is the number that matters. df -i counts inodes, since a disk can be full of tiny files while it still has free bytes. In vmstat the first line is an average since boot, the next ones are live, and wa is time spent waiting for disks.')}
<p>The load. 0.84 with four cores. That is relaxed. With 12 on four cores people would be waiting in a queue.</p>
<p>The memory. Here nearly everybody makes the same mistake. They look at <code>free</code>, see a small number, and are frightened. But Linux uses free memory to keep files in it that might be needed again, <code>buff/cache</code>. If a program needs the room, it is cleared at once. It is like a shelf on which you put things for the time being because it happens to be empty. The number that counts is on the far right: available.</p>
<p>The disk. 41 per cent, fine. From 80 on you begin to think about it, and at 95 you are already late. And look at the second line, <code>df -i</code>. A disk can also run out of inodes, the index cards for files. If a program has created ten million tiny files, then 40 per cent of the space is free, and still it says &ldquo;No space left on device&rdquo;. If somebody swears that there is room, look there.</p>
<p>Waiting. In the <code>vmstat</code> output the columns <code>wa</code> and <code>b</code> tell you whether everybody is waiting for the disk.</p>
{note('When memory runs out, the kernel’s OOM killer stops a process to save the system. The journal then has a line like “Out of memory: Killed process 2261 (java)”. Find it with <code>sudo journalctl -k -g "out of memory"</code> or <code>sudo dmesg -T | grep -i oom</code>.', 'warn')}
<p>The kernel has a harsh rule for the case that the memory is used up. Before the whole computer comes to a standstill, one has to go. It takes the one that occupies the most, and that is often precisely the program on whose account the server exists. You then find no farewell in the log of the program itself. It was given no time for it. The entry is in the log of the kernel. So if a program has disappeared without a word, look there.</p>
''', kw=['uptime', 'load average', 'nproc', 'free -h', 'available memory', 'df -h', 'df -i', 'inodes', 'du -sh', 'vmstat', 'dmesg', 'OOM killer', 'health check'])

K.lesson('practice', 'Practice: investigate an incident in the practice shell', f'''
<h3>Your turn</h3>
<p>In the practice shell a restless night is waiting. There is more than one thing in it. Before you type, write down what you want to know, as a question in words. Then look for the command. In the end you should be able to say in three sentences what happened, and in what order.</p>
{lab('Read the logs like an admin', [
    ('Try to read /var/log/auth.log as yourself.', 'cat /var/log/auth.log', [{'cmd': r'auth\.log'}, {'code': 1}]),
    ('Count the lines with Failed password in auth.log, using sudo.', 'sudo grep -c "Failed password" /var/log/auth.log', [{'out': '^12$'}]),
    ('List the addresses of the failed logins with a count for each, busiest first.', """sudo grep "Failed password" /var/log/auth.log | grep -oE "from [0-9.]+" | sort | uniq -c | sort -rn""", [{'out': '7 from 203\\.0\\.113\\.7'}]),
    ('Show all journal entries of priority err or worse from today.', 'sudo journalctl -p err --since today', [{'out': 'Out of memory'}]),
    ('Show only the kernel messages that mention memory, ignoring case.', 'sudo journalctl -k -g memory', [{'out': 'Killed process 2261'}]),
    ('Find who ran sudo, using the journal field _COMM.', 'sudo journalctl _COMM=sudo', [{'out': 'incorrect password attempts'}]),
    ('Write the message "incident reviewed" into the system log with the tag ops.', 'logger -t ops "incident reviewed"', [{'cmd': r'logger\s+-t\s+ops'}]),
    ('Show the journal entries with the tag ops.', 'sudo journalctl -t ops', [{'out': 'ops: incident reviewed'}])])}
''', kw=['log lab', 'incident investigation', 'auth.log practice', 'journalctl practice', 'logger practice'])

K.lesson('levels', 'Logs and monitoring from school to research', f'''
<h3>A thousand logbooks</h3>
<p>With one computer you read on the computer itself. With fifty you can no longer do that. So all of them send their entries to a central place, where they can be searched together. This has a second advantage that is just as important. If somebody breaks into a computer, then the first thing they do is to tear the page out of the logbook. A copy that has long been somewhere else they can no longer tear out.</p>
<p>In such systems lines are no longer written for people but in a form that machines can take apart easily: <code>time=... level=error order=1042 reason=timeout</code>. Then you can ask questions like &ldquo;how many orders failed yesterday between three and four because of a timeout&rdquo; without having to build a regular expression for it.</p>
<p>And to the logs come the metrics, numbers over time. A log tells you what happened. A curve tells you that something has been building up. A disk that grows by two per cent a day will be full in three weeks, and no line in the log will tell you so. That is why you need both.</p>
{ladder(
    '<p>Logs are the diary of a computer. When something breaks, look at the newest errors first: <code>sudo journalctl -p err -b</code> and the log of the program that failed.</p>',
    '<p>Make the journal persistent, set size limits in journald.conf, and rotate text logs. Ship logs off the machine (rsyslog forwarding, systemd-journal-upload), so an attacker who becomes root cannot erase the trail. Watch disk, memory, load and failed units, and alert before users notice.</p>',
    '<p>Central stacks collect logs and metrics from many machines: the ELK stack (Elasticsearch, Logstash, Kibana) or Grafana Loki for logs, Prometheus with node_exporter and Grafana for metrics, and alerting rules on top. Structured logs (key=value or JSON) are much easier to search than free text. auditd records security events such as file access and commands for compliance.</p>',
    '<p>Observability research and practice join logs, metrics and traces (OpenTelemetry) to follow one request across many services. Studies of large outages, such as the published post-mortems of cloud providers, show that missing or misleading monitoring often delays recovery more than the fault itself. Log parsing research (for example the Drain algorithm and the LogHub data sets) turns free-text lines into templates so machine learning can spot unusual patterns.</p>')}
{scene('the disk that filled up at 3 a.m.', '<p>A web server stopped answering at night. <code>df -h</code> showed / at 100 percent, and <code>du -h --max-depth=1 /var | sort -h</code> pointed at /var/log/myapp, where a debug log had grown to 40 GB because it had no rotation rule. The fix added a logrotate rule with <code>size 500M</code> and <code>rotate 5</code>, set <code>SystemMaxUse=1G</code> for the journal, and added a disk alert at 80 percent so the next problem pages someone hours earlier.</p>')}
<h3>A second example: the freezer that was opened at night</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A food bank near Malmö has a cold store, and a small Linux computer records its temperature. On Monday morning some of the goods have thawed, although the display says minus 18. Everybody suspects the cooling unit. The technician can come on Thursday.</p>
<p>Ylva reads the log. She does not go through it from the top. First she asks for everything above minus 10: <code>awk '$3 &gt; -10' temp.log</code>. There are 38 lines, all of them between 23.50 and 00.30 on Sunday. So it was warm for forty minutes, and then cold again. A broken unit does not behave like this. It gets warm and stays warm.</p>
<p>Second question: what else happened at 23.50? In the same folder there is the log of the door contact. <code>open 23:41</code>, <code>closed 00:12</code>. Half an hour. Third question: is that the first time? <code>grep open door.log | awk '{{print $2}}' | sort | uniq -c</code>. Every Sunday at about this time, but usually for two minutes.</p>
<p>On Sunday nights a driver brings bread. This time there had been so much that he had to go four times, and he had wedged the door open with a crate. Nobody had told him what that means.</p>
<p>The technician is not needed. A bell is fitted that rings when the door has been open for more than three minutes. What had solved the case were three questions to two files. And the fact that somebody had once had the idea of writing down when a door opens.</p>
<h3>A wrong belief: more logging is better</h3>
<p>If something goes wrong, the first impulse is to have everything written down from now on. After a week there are 40 gigabytes, and in them the one important line cannot be found any more, or the disk is full. A good logbook has little in it, but what is in it says when, who, what, and why. &ldquo;Error&rdquo; is not an entry. &ldquo;Order 1042 not saved, database did not answer within 30 s&rdquo; is one. If you write programs yourself, imagine while writing each message a person who reads it at three in the morning and has never seen your program.</p>
<h3>What you should take with you</h3>
<ul><li>Two places: the journal, with <code>journalctl</code>, and the files in <code>/var/log</code>.</li><li>Begin with <code>journalctl -p err --since today</code>. Then narrow it down with <code>-u</code>, <code>--since</code> and <code>-g</code>.</li><li><code>-b -1</code> shows the time before the last start, if the journal is kept permanently.</li><li>Do not read, count: <code>grep</code>, <code>sort</code>, <code>uniq -c</code>. And always ask as well whether somebody got in.</li><li>Every log needs a rule for when it is thrown away.</li><li>First minute: load against cores, <code>available</code>, disk, inodes, and the kernel log.</li></ul>
<p>Something for today: type <code>journalctl -p err -b</code> on your computer. On almost every one there is something there. Choose one of the messages, find out what it means, and decide whether it matters to you. Most of them are harmless. But afterwards you know what your normal noise sounds like, and you will hear it when something is different.</p>
''', kw=['persistent journal', 'log forwarding', 'central logging', 'ELK', 'Loki', 'Prometheus', 'node_exporter', 'Grafana', 'structured logging', 'auditd', 'OpenTelemetry', 'log parsing', 'monitoring alerts'])

K.quiz('e', 'Which command reads the systemd journal?', ['syslog', 'journalctl', 'logread', 'cat /var/journal'], 1, 'Journal control.', 'journalctl.')
K.quiz('e', 'Where are most text log files kept?', ['/etc/log', '/var/log', '/tmp/log', '/usr/log'], 1, 'Variable data.', '/var/log.')
K.quiz('e', 'Which log file holds ssh logins and sudo use on Ubuntu?', ['/var/log/dpkg.log', '/var/log/auth.log', '/var/log/kern.log', '/var/log/boot.log'], 1, 'Authentication.', 'auth.log, or secure on RHEL.')
K.quiz('e', 'Which command shows free memory in readable units?', ['df -h', 'free -h', 'du -h', 'mem -h'], 1, 'Free.', 'free -h.')
K.quiz('m', 'Which option shows only the messages of one service?', ['journalctl -p', 'journalctl -u NAME', 'journalctl -k', 'journalctl -b'], 1, 'Unit.', '-u selects a unit.')
K.quiz('m', 'journalctl -p err shows which priorities?', ['Only err', 'err and everything more serious', 'Everything except err', 'Only warnings'], 1, 'And worse.', 'err, crit, alert, emerg.')
K.quiz('m', 'Which command follows new journal lines as they arrive?', ['journalctl -f', 'journalctl -r', 'journalctl -n', 'journalctl -o'], 0, 'Follow.', '-f follows.')
K.quiz('m', 'What does logrotate do with a log that is due?', ['Deletes it', 'Renames it, starts a new one, compresses and removes old copies', 'Emails it', 'Encrypts it'], 1, 'Rotate.', 'The old copies are numbered and limited.')
K.quiz('m', 'In free -h, which column tells how much memory programs can still get?', ['free', 'available', 'shared', 'total'], 1, 'Available.', 'The cache is given back on demand.')
K.quiz('h', 'The load average is 8.0 on a machine with 4 CPUs. What does it mean?', ['The machine is idle', 'Twice as much work wants CPU time as the CPUs can do', '8 users are logged in', 'Memory is full'], 1, 'Compare with nproc.', 'Load above the CPU count means waiting.')
K.quiz('h', 'df -h shows free space, but writing a file fails with No space left on device. What should you check?', ['free -h', 'df -i for inodes', 'uptime', 'nproc'], 1, 'Many tiny files.', 'Inodes can run out first.')
K.quiz('h', 'Why add postrotate with a reload to a logrotate rule?', ['To compress faster', 'So the program reopens its log instead of writing to the renamed file', 'To send mail', 'It is required syntax'], 1, 'Open file.', 'The program keeps the old file open otherwise.')
K.quiz('h', 'journalctl -b -1 says there is no such boot. What is the likely reason?', ['The disk is broken', 'The journal is kept only in memory', 'You need -u', 'The kernel is old'], 1, 'Persistent storage.', 'Create /var/log/journal or set Storage=persistent.')
K.quiz('x', 'Why ship logs to another machine?', ['To save disk space only', 'So an attacker who gains root cannot erase the evidence', 'journalctl needs it', 'It makes logs faster'], 1, 'Tamper.', 'Remote copies survive a compromise.')

K.calc('e', 'Priorities go from 0 (emerg) to 7 (debug). How many levels does journalctl -p err show?', '4', 'err and more serious.', ['err is 3.', 'Levels 0, 1, 2 and 3.', eq('4 levels')], check=4)
K.calc('e', 'logrotate keeps rotate 7 old files plus the current one. How many files exist at most?', '8', 'Add the current one.', ['7 old files.', 'Plus app.log itself.', eq('7 + 1 = 8')], check=8)
K.calc('m', 'Failed logins: 7 from one address, 3 from another, 2 from a third. What percent came from the busiest address, rounded?', '58', 'Part of the total.', ['The total is 12.', '7 ÷ 12 = 0.583.', eq('58 %')], check=58)
K.calc('m', 'A load average of 3.0 on 4 CPUs. What percent of CPU capacity is wanted?', '75', 'Load divided by CPUs.', ['3 ÷ 4.', 'Times 100.', eq('75 %')], check=75)
K.calc('h', 'A log grows 2 GB a day, rotated daily with rotate 7 and compression that shrinks old files to 10 percent. About how many GB does it use in total?', '3.4', 'One plain, seven compressed.', ['The current file is up to 2 GB.', 'Seven old files at 0.2 GB are 1.4 GB.', eq('2 + 1.4 = 3.4 GB')], check=3.4)
K.calc('h', 'A disk has 16777216 inodes and 16557104 are free. How many are used?', '220112', 'Subtract.', ['Total minus free.', '16777216 − 16557104.', eq('220112')], check=220112)

K.must('Two log systems', 'The journal (journalctl) and text files in /var/log (syslog, auth.log, kern.log, dpkg.log). Many need sudo or the adm group.')
K.must('journalctl filters', '-u unit, -p err, -b boot, --since and --until, -g pattern, -k kernel, -f follow, _COMM=name.')
K.must('Text logs', 'grep, awk, sort, uniq -c and sort -rn answer most questions. zgrep for rotated files, logger to write your own lines.')
K.must('logrotate', 'Rules in /etc/logrotate.d: daily or size, rotate N, compress, postrotate reload. Test with -d, force with -f.')
K.must('Health', 'uptime and nproc for load, free -h available, df -h and df -i, du for big folders, vmstat, dmesg for the kernel and OOM kills.')

T = K.topic(
    slug='logs-health', topic='logs-health',
    step=(2, 'Boot, services and logs', 'lx-admin-2', 'Follow the boot from firmware to login, manage services with systemd, and read the logs to find out what went wrong.', 'Intermediate'),
    title='Logs and health checks: journalctl, /var/log and logrotate', short='Logs and health', badge='2.2', minutes=55, added='2026-11-23',
    lead='Find the lines that explain a problem in the systemd journal and the text logs of /var/log, keep logs from filling the disk with logrotate, and check load, memory, disk and the kernel in a minute.',
    desc='The systemd journal and journalctl filters (-u, -p, -b, --since, -g, -k, -f, _COMM=), syslog priorities, persistent journals, rsyslog files such as syslog and auth.log, dpkg and apt logs, grep and awk on logs, logger, logrotate rules and testing, uptime and load average, free, df and inodes, du, vmstat, dmesg and the OOM killer.',
    summary='The journal and journalctl, text logs in /var/log, log analysis, logrotate, quick health checks.',
    keywords=['journalctl', 'journal', '/var/log', 'syslog', 'auth.log', 'logrotate', 'logger', 'dmesg', 'uptime', 'free', 'df', 'vmstat'],
    recap='<p>The journal, read with journalctl and its filters, and the text files in /var/log record what the system does. grep, awk and uniq turn text logs into answers, logrotate keeps them small, and uptime, free, df, vmstat and dmesg give a quick picture of load, memory, disk and kernel trouble.</p>')
