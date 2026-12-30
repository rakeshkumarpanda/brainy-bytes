# Internals and advanced 3.3: full revision of the Unix and Linux course. The whole course on one page, the numbers
# that come up again and again (permission bits, umask, cron fields, exit codes, CIDR), pipelines read step by step,
# incidents solved with commands from every section, one mixed practice lab, and how Linux is examined at school,
# university and in the hands-on certifications.
# Sources: the earlier chapters of this course and their man pages: chmod(1), umask in the bash manual, crontab(5),
# bash(1) on exit status 128 + n, ip(8), sort(1), uniq(1), awk (gawk manual). Exam facts from the public pages of the
# Linux Professional Institute (LPIC-1, exams 101 and 102), CompTIA Linux+, Red Hat (RHCSA, exam EX200, hands-on)
# and the Linux Foundation (LFCS, hands-on). No question is copied from any real exam.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('map', 'The whole course on one page', f'''
<h3>The view back from the pass</h3>
<p>After a day&rsquo;s hike you stand at the top and turn round. Down there is the car park, there the bridge, there the long stretch through the wood that did not seem to end. While you were walking, you only ever saw the next bend. Now you see that it was one way.</p>
<p>This chapter is the pass. It teaches you nothing new. It shows you how the parts belong together, asks you about what you really must know by heart, and finally leaves you alone with a few incidents, as they will happen to you out there.</p>
{table(['Part', 'Chapters', 'Commands to know by heart'], [
    ['Foundations', '1.1 to 3.2: what Linux is, the shell, help, the file tree, files, reading files, permissions, editors', '<code>pwd ls cd man mkdir cp mv rm cat less head tail chmod chown nano vim</code>'],
    ['Power tools', '1.1 to 4.2: redirection, pipes, grep, sed, awk, find, archives, processes, variables', '<code>&gt; &gt;&gt; 2&gt;&amp;1 | sort uniq wc cut grep -E sed -i awk find xargs tar ps kill jobs export</code>'],
    ['Scripting', '1.1 to 4.2: first scripts, expansions, decisions, loops, functions, arrays, robust scripts, scheduling', '<code>#!/bin/bash $1 "$@" [[ ]] if case for while read local set -euo pipefail trap crontab</code>'],
    ['Administration', '1.1 to 4.3: users, packages, systemd, logs, disks, LVM and backups, networking, SSH, firewall', '<code>sudo useradd apt systemctl journalctl df du lsblk mount lvcreate rsync ip ss ssh ufw</code>'],
    ['Internals and advanced', '1.1 to 3.3: kernel, processes, files inside, memory, containers, performance', '<code>strace /proc stat ln lsof free vmstat unshare setcap iostat pidstat perf</code>']])}
<p>Read the table from the bottom upwards for once, and you will notice something. At the bottom are system calls, inodes, processes. At the top <code>cp</code> and <code>cat</code>. In the first chapters you used things without knowing what was behind them. <code>&gt;</code> was a sign that one types. Now you know that the shell makes a copy of itself, that the copy opens a file, puts it in place of its output number 1 and only then turns into the program. The same sign, only that now you can see through it.</p>
<p>If you want to test how much of it has stayed, take one row and explain each command in it aloud, in one sentence, as if to a child. Where you falter, go back. Where you begin to talk about it with pleasure, you have understood it.</p>
<p>There are a few threads that run through the whole course, and it is worth picking each of them up once.</p>
<p>Everything can be addressed like a file. That was in the first section, and it seemed like a curiosity. Later the disk was a file, then the network card, then a process, and in the end the limit for a container was a number that one writes into a file with <code>echo</code>.</p>
<p>Small tools that do one thing. <code>sort</code> cannot count and <code>uniq</code> cannot sort. Together they answer nearly every question of the kind &ldquo;what occurs how often&rdquo;. The same idea returned with services, with timers and with containers.</p>
<p>Nobody gets more than they need. First it was the rights of a file, then sudo instead of root, then a user of its own for every service, then the firewall, then a single capability. It was always the same thought, on another floor.</p>
<p>Try it out before it counts. <code>echo</code> in front of the <code>rm</code>, <code>sed</code> without <code>-i</code>, <code>--dry-run</code>, <code>sshd -t</code>, <code>netplan try</code>, <code>findmnt --verify</code>. Nearly every dangerous command has a harmless sibling. Whoever knows the siblings sleeps better.</p>
{table(['Exam or path', 'Format', 'Where this course covers it'], [
    ['School and university Unix exams', 'Short answers, command output to predict, small scripts on paper', 'Foundations, Power tools, Scripting'],
    ['LPIC-1 (Linux Professional Institute, exams 101 and 102)', 'Multiple choice and fill in the blank', 'all parts, with Administration for packages, boot, disks and networking'],
    ['CompTIA Linux+', 'Multiple choice and performance based questions', 'Administration, Scripting, Firewall and Performance'],
    ['RHCSA (Red Hat, exam EX200) and LFCS (Linux Foundation)', 'Hands-on tasks on live systems, no multiple choice', 'every lab, and the practice shell, but on RHEL use dnf and firewalld instead of apt and ufw'],
    ['Job interviews for DevOps, SRE and support', 'Troubleshooting stories and “what happens when”', 'Advanced chapters and the incident lesson here']])}
<p>If you want to take an exam, look at the column in the middle first and not at the list of topics. It makes a great difference how the questions are asked. In a test with four possible answers you have to be able to recognise. In the exams by Red Hat and the Linux Foundation there is a real computer in front of you, and it says: &ldquo;The website must still be running after a restart.&rdquo; Nobody asks what the command is called. At the end somebody restarts the computer and looks.</p>
<p>For these the most frequent mistake is always the same, and you know it from the chapter on services: <code>start</code> typed, <code>enable</code> forgotten. Make it a habit to restart the practice computer after every task. If it still works then, you have done it properly.</p>
{note('Hands-on exams reward speed with man pages, <code>--help</code> and tab completion more than memory. Practise every lab here without looking at the hints.', 'tip')}
''', kw=['revision', 'course summary', 'Linux exam', 'LPIC-1', 'CompTIA Linux+', 'RHCSA', 'EX200', 'LFCS', 'hands-on exam', 'interview preparation', 'commands to know'])

K.lesson('numbers', 'The numbers that come up again and again', f'''
<h3>What should be in your fingers</h3>
<p>A carpenter does not look up how many millimetres a centimetre has. There are a few things for which looking them up costs more than knowing them. With Linux these are surprisingly few. They all fit in one table.</p>
{table(['Topic', 'Rule', 'Example', 'Chapter'], [
    ['Permission bits', 'r = 4, w = 2, x = 1, one digit each for user, group, others', '<code>chmod 640</code> is rw-r-----', 'Foundations 3.1'],
    ['umask', 'new files start at 666, folders at 777, umask bits are taken away', 'umask 027: files 640, folders 750', 'Foundations 3.1'],
    ['Special bits', 'SUID 4, SGID 2, sticky 1, as a fourth digit in front', '<code>chmod 1777 /tmp</code>, <code>chmod 2775 shared</code>', 'Foundations 3.1'],
    ['Exit status', '0 is success, 1 to 125 errors, 126 not executable, 127 not found, 128 + n killed by signal n', 'SIGKILL (9) gives 137, Ctrl+C (SIGINT, 2) gives 130', 'Scripting 2.1, Power 4.1'],
    ['cron fields', 'minute, hour, day of month, month, day of week', '<code>30 2 * * 1-5</code> is 02:30 Monday to Friday', 'Scripting 4.2'],
    ['File descriptors', '0 stdin, 1 stdout, 2 stderr', '<code>cmd &gt; out.log 2&gt;&amp;1</code>', 'Power 1.1'],
    ['CIDR', 'a /n network has 2 to the power (32 − n) addresses, minus 2 for hosts', '/24: 256 addresses, 254 hosts', 'Admin 4.1'],
    ['Ports', '22 SSH, 53 DNS, 80 HTTP, 443 HTTPS, below 1024 need root or CAP_NET_BIND_SERVICE', '<code>ss -tln</code>', 'Admin 4.1, Advanced 3.1']])}
<p>Do not learn them as numbers. Learn them with the reason, then they stay by themselves.</p>
<p>Why 4, 2 and 1? Because every combination then gives a different sum. 5 can only be 4 and 1, that is reading and executing. With 3, 2 and 1 a 3 could mean two things.</p>
<p>Why does a new file begin with 666 and a folder with 777? Because a file should not be executable just like that, but a folder has to have the <code>x</code>, since otherwise nobody gets in.</p>
<p>Why 128 plus the signal? Because the numbers below are taken by the programs themselves. Above it begins the area of &ldquo;it did not go of its own accord&rdquo;.</p>
<p>Why two addresses fewer than one calculates in a /24? The first one is the name of the street, and the last means &ldquo;to everybody in this street&rdquo;. You cannot give either to a computer.</p>
{run('Check three of the rules on a real shell', """umask 027
touch report.txt
mkdir private
stat -c '%a %A %n' report.txt private
printf '%o\\n' $(( 0666 & ~0027 ))
sleep 30 &
kill -9 $!
wait $!
echo "exit status: $?"
bash -c 'nosuchcommand' 2>/dev/null
echo "exit status: $?\"""", note='With umask 027 a new file gets 640 and a new folder 750, and the shell arithmetic shows the same: 666 with the bits of 027 taken away is 640. A sleep killed with signal 9 reports 128 + 9 = 137, and a command that is not found reports 127.')}
<p>The box does what you should do with every rule that you do not quite believe: it tries it out. With umask 027 a file gets 640 and a folder 750. Calculated and measured, and they agree. The killed <code>sleep</code> leaves 137, the command that does not exist 127.</p>
<p>Something similar applies to the times in <code>cron</code>. Do not read the five fields as numbers but as a sentence from right to left. <code>30 2 * * 1-5</code>: Monday to Friday, every month, every day, at 2, and 30 minutes past. If you say it aloud, you will notice a mistake at once. A <code>* 2 * * *</code> then reads &ldquo;every day, at 2, every minute&rdquo;, and that is sixty times and certainly not what was meant.</p>
{steps('Read a permission string in five seconds', [
    'Take <code>-rwxr-x---</code>. The first character is the type: - file, d folder, l link.',
    'Split the rest into three groups: rwx, r-x, ---.',
    'Add r 4, w 2, x 1 in each group: 7, 5, 0.',
    'So it is 750: the owner may do everything, the group may read and run, others nothing.',
    'An s in the user group means SUID, in the group group SGID, and a t in the last group the sticky bit.'])}
<p>Practise reading the rights until you no longer notice that you are doing it. <code>ls -l /usr/bin | head -20</code>, and then through line by line, aloud: seven five five, seven five five, four seven five five. After two evenings it is as easy as reading the time.</p>
''', kw=['chmod octal', 'permission digits', 'umask 027', 'SUID SGID sticky', 'exit status 137', 'exit status 127', '128 + n', 'cron fields', 'file descriptors', 'CIDR hosts', 'well known ports', 'read permission string'])

K.lesson('pipes', 'Read and build pipelines', f'''
<h3>Reading a sentence with several verbs</h3>
<p>A pipeline looks difficult if you look at all of it at the same time. It is like a long sentence. Nobody understands it by staring at it. You read it from left to right, and after each <code>|</code> you stop and ask: what is lying on the conveyor belt now?</p>
{run('Three classic pipelines on the practice files', """sort fruits.txt | uniq -c | sort -rn | head -n 3
awk -F, 'NR > 1 { sum[$2] += $3; n[$2]++ } END { for (s in sum) printf "%s %.1f\\n", s, sum[s] / n[s] }' marks.csv | sort
grep ERROR logs/app.log | cut -d' ' -f2,4-
ls -l | awk 'NR > 1 { total += $5 } END { print total, "bytes in", NR - 1, "entries" }'""", note='First: sort puts equal lines next to each other, uniq -c counts each run, sort -rn puts the biggest count first, head keeps three. Second: awk splits marks.csv at commas, skips the header, adds up the scores and counts per subject, and prints the average. Third: grep keeps the error lines and cut keeps the time and the message. Fourth: awk adds up the size column of ls -l.')}
<p>Let us do it with the first one. <code>sort fruits.txt</code>: the fruit, in alphabetical order, equal ones beside each other. <code>uniq -c</code>: each kind once, with a number in front. <code>sort -rn</code>: the largest number first. <code>head -n 3</code>: only three of them. If you had to find it out yourself, build it in the same way: type the first part, look, add the second, look.</p>
<p>The second is somewhat denser, and here too it helps to read slowly. <code>-F,</code> cut at the commas. <code>NR &gt; 1</code> not the heading. <code>sum[$2] += $3</code> for each subject one drawer, and into it the marks. <code>n[$2]++</code> and count along. At the end go through all the drawers and divide. Everything that you do in a spreadsheet with a pivot table stands here in one line.</p>
<p>And the third one: <code>cut -d' ' -f2,4-</code>, the second field and everything from the fourth on. So the date at the front and the word ERROR drop out, and what remains is what a person wants to read: when, and what.</p>
{table(['Need', 'Pattern', 'Chapter'], [
    ['how often does each value occur', '<code>sort | uniq -c | sort -rn</code>', 'Power 1.2'],
    ['sum or average a column', "<code>awk '{ s += $3 } END { print s }'</code>", 'Power 2.3'],
    ['change text in many files', "<code>grep -rl old . | xargs sed -i 's/old/new/g'</code>", 'Power 2.2 and 3.1'],
    ['find big old files', '<code>find /var/log -type f -size +100M -mtime +30</code>', 'Power 3.1'],
    ['save output and errors', '<code>./job.sh &gt; job.log 2&gt;&amp;1</code>', 'Power 1.1'],
    ['run a command for each line', '<code>while read -r host; do ssh "$host" uptime; done &lt; hosts.txt</code>', 'Scripting 2.2']])}
<p>These six patterns are worth more than sixty commands. In nine out of ten cases what you need is one of them, with small changes. So do not only learn the parts, learn the sentences.</p>
<p>And if a pipeline prints the wrong thing, do not change it at random. Cut it off. Put <code>| head</code> behind the first part and look, then behind the second. At one place what is on the belt is no longer what you believed. The fault is exactly there, and nowhere else. This is by the way the same procedure as with the network, from the bottom to the top, and as with every incident in the next lesson.</p>
{note('Filenames with spaces break <code>xargs</code> and unquoted loops. Use <code>find -print0 | xargs -0</code>, and always quote "$var" in scripts.', 'warn')}
''', kw=['pipeline', 'sort uniq -c', 'awk average', 'awk sum', 'grep cut', 'xargs sed', 'find size mtime', 'while read', 'print0', 'quote variables', 'predict output'])

K.lesson('incidents', 'Incidents: the whole course at work', f'''
<h3>Everything at the same time</h3>
<p>In a course one thing comes after another. In the real world nobody calls and says: &ldquo;Good morning, today I have a problem from chapter 3.1.&rdquo; They say: &ldquo;It doesn&rsquo;t work.&rdquo; What is needed then is not a single command. It is an attitude.</p>
<p>There are five steps, and it is worthwhile sticking to them even if you believe that you already know what it is. Look: what exactly is happening, and since when? Narrow down: with every question cut the number of possibilities in half. Find the cause, and not merely the first thing that is wrong. Repair. And then the step that nearly everybody leaves out: make sure that it does not come back, or that next time somebody notices it earlier.</p>
{play('lx-triage')}
<p>Go through all four incidents in the animation. Before each step stop and say what you would type now. You will see that from every part of the course something turns up. The full disk alone needs disks, files, processes and logs.</p>
{table(['Symptom', 'First commands', 'Usual causes', 'Chapters'], [
    ['No space left on device', '<code>df -h</code>, <code>df -i</code>, <code>du -xh --max-depth=1 /</code>, <code>lsof +L1</code>', 'logs, old kernels or images, deleted files still open, out of inodes', 'Admin 2.2 and 3.1, Advanced 2.1'],
    ['Service will not start', '<code>systemctl status</code>, <code>journalctl -u NAME -n 50</code>, the service’s config test', 'port in use, config error, wrong permissions, missing file', 'Admin 2.1 and 2.2'],
    ['Cannot connect over the network', '<code>ip -br addr</code>, <code>ip route</code>, <code>ping</code>, <code>ss -tln</code>, <code>nc -vz</code>, <code>ufw status</code>', 'nothing listening, firewall, wrong route or DNS', 'Admin 4.1 to 4.3'],
    ['Permission denied', '<code>ls -l</code>, <code>id</code>, <code>namei -l PATH</code>, <code>sudo -l</code>', 'missing x on a parent folder, wrong owner, not in the group yet (log in again)', 'Foundations 3.1, Admin 1.1'],
    ['Server is slow', '<code>uptime</code>, <code>vmstat 1</code>, <code>top</code>, <code>iostat -xz 1</code>, <code>free -m</code>', 'CPU hog, swapping, a saturated disk', 'Advanced 2.2 and 3.2'],
    ['Script works by hand, fails in cron', '<code>grep CRON /var/log/syslog</code>, the job’s log, <code>env -i</code> test', 'PATH, missing variables, relative paths', 'Scripting 4.2']])}
<p>Print this table out and hang it up. The second column is not a solution but a beginning, and that is what is missing at such moments. Whoever knows the first three commands stays calm. And whoever stays calm finds it.</p>
<p>There are also things that one should not do, and at night they are especially tempting. Do not restart before you have looked, since with the restart the traces disappear too. Do not delete anything whose purpose you do not know, but move it. Do not change three things at the same time. And do not be ashamed to wake somebody up. A person who asks at midnight costs half an hour of sleep. One who does not ask sometimes costs the whole weekend.</p>
<p>If you want to practise, then do it with a partner. One of you breaks something on a practice computer: fills the disk, changes a right, writes a typing mistake into a configuration, closes a port. The other finds it. After that you swap. It costs nothing, and you will learn more in one evening than from a hundred questions with four possible answers.</p>
{scene('the full disk at midnight', '<p>A monitoring alert said the root file system was at 100 %. <code>df -h</code> confirmed it, but <code>du</code> found only 20 GB of the 40 GB. <code>sudo lsof +L1</code> showed a 19 GB debug log that someone had deleted while the app still wrote to it. Restarting the app gave the space back. The team then added a logrotate rule with copytruncate, a disk alert at 80 %, and a note in the runbook. Three chapters (disks, files inside, logs) solved one incident.</p>')}
<p>Look again at the end of this story. The disk had space again after a minute. A beginner would have stopped there. The team did three more things: a rule for the log, an alarm at 80 per cent, and a paragraph in the notebook. The first minute saved the night. The three things saved all the later ones.</p>
''', kw=['troubleshooting', 'incident', 'no space left on device', 'df -i', 'lsof +L1', 'service will not start', 'address already in use', 'connection refused', 'connection timed out', 'permission denied', 'namei', 'cron PATH', 'runbook'])

K.lesson('practice', 'Final practice: one lab across the course', f'''
<h3>The last lab</h3>
<p>Twelve tasks across the entire course. Do them without the hints at first. If you cannot get any further, do not look at the hint straight away, but at <code>man</code> or <code>--help</code>. That is what you will do out there as well. Afterwards write down the two tasks for which you needed longest. These are the two chapters that you read once more tomorrow.</p>
{lab('The whole course', [
    ('Show the folder you are in.', 'pwd', [{'out': r'^/home/learner$'}]),
    ('Count the lines of fruits.txt that contain apple.', 'grep -c apple fruits.txt', [{'out': r'^3$'}]),
    ('Print each fruit with its count, most common first.', 'sort fruits.txt | uniq -c | sort -rn', [{'out': r'^\s+3 apple'}]),
    ('Add up the scores (column 3) of marks.csv, skipping the header, with awk.', "awk -F, 'NR > 1 { s += $3 } END { print s }' marks.csv", [{'out': r'^481$'}]),
    ('Show only the ERROR lines of logs/app.log.', 'grep ERROR logs/app.log', [{'out': 'payment failed'}]),
    ('Create the folder projects/site.', 'mkdir projects/site', [{'exists': '/home/learner/projects/site'}]),
    ('Give projects/site the mode 750.', 'chmod 750 projects/site', [{'mode': ['projects/site', '750']}]),
    ('Pack the logs folder into logs.tar.gz.', 'tar czf logs.tar.gz logs', [{'exists': '/home/learner/logs.tar.gz'}]),
    ('Check whether nginx is running.', 'systemctl is-active nginx', [{'out': r'^active$'}]),
    ('List the TCP ports that are listening, as numbers.', 'ss -tln', [{'out': r':80\s'}]),
    ('Show how full the root file system is, in human units.', 'df -h /', [{'out': r'/dev/sda1\s+40G'}]),
    ('Show the run queue and CPU split with vmstat, every second, 2 times.', 'vmstat 1 2', [{'out': r'r\s+b\s+swpd'}])])}
''', kw=['final lab', 'mixed practice', 'revision lab', 'grep -c', 'uniq -c', 'awk sum', 'chmod 750', 'tar czf', 'systemctl is-active', 'ss -tln', 'df -h', 'vmstat'])

K.lesson('levels', 'Where to go from here', f'''
<h3>And now</h3>
<p>You have now got to know a system that runs on most of the web servers in the world, on every Android telephone and on the five hundred fastest computers on earth. And, this is something unusual, all of it is open. You can read every line of it. If you ever want to know how <code>ls</code> really works, then the answer is not in a book but in the source, and since this course you know enough to understand it.</p>
<p>Three ways lead on from here. Wider: containers and Kubernetes, cloud, automation with Ansible and Terraform. All of this stands on what you know now. Deeper: the kernel, a small module of your own, eBPF. Or into the community: every distribution is looking for people who test packages, translate texts and answer questions. You do not have to be an expert for that. You only have to be one step further along than the person who is asking.</p>
{ladder(
    '<p>You can move around the file tree, make, copy and delete files, read them, set permissions, and string commands together with pipes. That is enough to use any Linux computer, a Raspberry Pi or a phone’s terminal app with confidence.</p>',
    '<p>You can write robust Bash scripts, schedule them, run a server with users, packages, services, logs, disks, backups, SSH and a firewall, and find out why something fails or is slow. That covers LPIC-1, Linux+ and most of RHCSA and LFCS.</p>',
    '<p>Next steps for a job: configuration management with Ansible, containers with Docker and Kubernetes, CI/CD pipelines (the Git and CI/CD subject on this site), monitoring with Prometheus and Grafana, and cloud servers. Practise on a spare VM and break it on purpose.</p>',
    '<p>For depth: read the kernel source and its documentation, write a small kernel module or an eBPF program, study the C standard library and system calls (Advanced 1.1), and follow LWN.net for kernel development. Research topics include schedulers, file systems, memory tiering, and secure isolation.</p>')}
{scene('the intern who learned by breaking things', '<p>An intern got a spare cloud VM and one rule: break it, then fix it, and write down how. Week one, a <code>chmod -R 700 /</code> on a test copy taught how much depends on permissions. Week two, a full disk and a deleted open file. Week three, a wrong firewall rule that locked out SSH, fixed through the cloud console. After two months the notes were the team’s best runbook, and the intern passed RHCSA.</p>')}
<h3>A second example: the first night alone</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Renske has been working for four months at a small company near Groningen that runs booking websites for camp sites. Tonight she is on call alone for the first time. At 23.40 the telephone rings. &ldquo;The site is down.&rdquo;</p>
<p>Her first impulse is to restart everything. Instead she takes a sheet of paper and writes down the time. Look. <code>curl -I</code> from her laptop: &ldquo;502 Bad Gateway&rdquo;. So something answers. The name is right, the network is right, the firewall lets her through, and nginx is running. In a single command four chapters have been ticked off.</p>
<p>Narrow down. 502 means: nginx is asking the program behind it, and that does not answer. <code>systemctl status booking</code>: &ldquo;failed&rdquo;, since 23.31. <code>journalctl -u booking -n 30</code>: &ldquo;OSError: No space left on device&rdquo;. <code>df -h</code>: 100 per cent. She already has her finger on <code>rm</code>, and takes it away again.</p>
<p>Cause. <code>du -xh --max-depth=1 / | sort -h</code>, then one level further down. <code>/var/backups</code>, 61 gigabytes. In it eleven copies of the database, all from today. Every hour one. She looks into the timer. It should say <code>OnCalendar=daily</code>. It says <code>hourly</code>. In the log of <code>/etc</code>, which her predecessor had put under Git, there stands the change, from this morning, with the name of a colleague and the text &ldquo;test, will change back&rdquo;.</p>
<p>Repair. She does not delete the copies. She moves the oldest nine to the backup server with <code>rsync</code>, checks there, and only then removes them here. <code>systemctl start booking</code>. <code>curl -I</code>: 200. 00.17. The timer goes back to daily.</p>
<p>Not again. An alarm at 80 per cent. In the backup script a line that keeps only the last seven. And a note for the morning, without any reproach: what happened, when, why, and what is different now.</p>
<p>At breakfast the colleague reads it, turns red, and brings a cake the next day. Renske looks at her sheet of paper. There are eight commands on it. She had learned every one of them at some time on a boring afternoon, and had wondered then what she would ever need it for.</p>
<h3>A wrong belief: real experts know everything by heart</h3>
<p>Look over the shoulder of somebody who has been doing this for twenty years. They type <code>man tar</code>. They search on the internet for how to write a loop over file names in bash, for the thousandth time. What sets them apart is not their memory. It is that they know what to look for, that they can tell a good answer from a bad one, that they try it out somewhere harmless first, and that they write down what they have done. You can begin with all four of these today.</p>
<h3>What you should take with you</h3>
<ul><li>It was one way: at the top commands, at the bottom system calls, and in between nothing magic.</li><li>A handful of numbers in your fingers, everything else in <code>man</code>.</li><li>Read pipelines from left to right, and ask after each <code>|</code> what is on the belt.</li><li>Look, narrow down, cause, repair, not again. In this order, at night as well.</li><li>After every task: does it still work after a restart?</li><li>Keep notes. The best manual for your computer is the one that you write yourself.</li></ul>
<p>Something for today, and for the last time: open an empty file, <code>linux-notes.md</code>. Write the three things into it that surprised you most in this course, each in one sentence and in your own words. Then put it under Git. In a year you will read it and smile, and by then it will be a good deal longer.</p>
''', kw=['next steps', 'Ansible', 'Docker', 'Kubernetes', 'CI/CD', 'Prometheus', 'Grafana', 'cloud', 'kernel module', 'eBPF program', 'LWN', 'homelab', 'break and fix'])

K.quiz('e', 'Which command shows the folder you are in?', ['ls', 'pwd', 'cd', 'where'], 1, 'Print working directory.', 'Foundations 1.2.')
K.quiz('e', 'What does chmod 640 file give?', ['rw-r-----', 'rwxr-----', 'rw-rw-r--', 'r--r-----'], 0, '6 = 4 + 2, 4 = r.', 'Foundations 3.1.')
K.quiz('e', 'Which operator sends output to a file and replaces what was there?', ['>>', '>', '|', '<'], 1, 'One arrow.', '>> appends.')
K.quiz('e', 'What does the exit status 127 mean in bash?', ['Success', 'Command not found', 'Killed', 'Permission denied'], 1, 'Not found.', '126 is not executable.')
K.quiz('m', 'umask is 027. What mode does a new folder get?', ['755', '750', '640', '770'], 1, '777 minus the bits.', 'Files get 640.')
K.quiz('m', 'What does <code>sort | uniq -c | sort -rn</code> produce?', ['Lines in random order', 'Each distinct line with its count, most common first', 'Only duplicate lines', 'Line numbers'], 1, 'Count runs.', 'Power 1.2.')
K.quiz('m', 'What does the cron line <code>0 */6 * * *</code> mean?', ['Every 6 minutes', 'At minute 0 of every 6th hour', 'At 06:00 only', 'Every 6 days'], 1, 'Minute first.', 'Scripting 4.2.')
K.quiz('m', 'A script runs fine by hand but fails from cron with “command not found”. The most likely reason?', ['cron is broken', 'cron runs with a short PATH', 'The disk is full', 'The script is too long'], 1, 'Environment.', 'Use full paths or set PATH.')
K.quiz('m', 'nginx will not start and its log says “Address already in use”. Which command finds the culprit?', ['df -h', 'ss -tlnp', 'free -m', 'lsblk'], 1, 'Ports.', 'Admin 4.1.')
K.quiz('h', 'df shows 100 % but du finds only half. What is a likely cause?', ['A broken disk', 'A deleted file still held open by a process', 'Too many folders', 'A wrong umask'], 1, 'lsof +L1.', 'Advanced 2.1.')
K.quiz('h', 'ssh says “Connection timed out” instead of “Connection refused”. What does that suggest?', ['sshd is not running', 'Packets are dropped, often by a firewall', 'Wrong password', 'Wrong key'], 1, 'Refused means a reply came.', 'Admin 4.3.')
K.quiz('h', 'A container sees PID 1 as its own shell. Which kernel feature does that?', ['cgroups', 'the PID namespace', 'chroot', 'seccomp'], 1, 'Namespaces.', 'Advanced 3.1.')
K.quiz('h', 'Load average is 9 on a 4 CPU server with id 70 % and wa 25 %. What do you check next?', ['CPU frequency', 'The disks, with iostat -xz 1', 'The firewall', 'The users'], 1, 'D state tasks.', 'Advanced 3.2.')
K.quiz('x', 'Which exams test Linux skills with hands-on tasks on a live system?', ['LPIC-1 only', 'RHCSA and LFCS', 'None', 'Every exam'], 1, 'Performance based.', 'Practise the labs without hints.')

K.calc('e', 'What octal mode is <code>rwxr-x---</code>?', '750', 'Add r 4, w 2, x 1 per group.', ['rwx = 7.', 'r-x = 5, --- = 0.', eq('750')], check=750)
K.calc('e', 'A process killed by SIGKILL (signal 9). What exit status does bash report?', '137', '128 + n.', ['128 + 9.', 'Signals add to 128.', eq('137')], check=137)
K.calc('m', 'umask 077. What mode does a new file get? (start from 666)', '600', 'Take bits away.', ['666 with the bits of 077 removed.', '6 stays, 6 and 6 become 0.', eq('600')], check=600)
K.calc('m', 'How many usable host addresses does a /26 network have?', '62', '2 to the power (32 − n), minus 2.', ['32 − 26 = 6.', '2 to the power 6 = 64.', eq('64 − 2 = 62 hosts')], check=62)
K.calc('m', 'A cron job runs at <code>*/15</code> minutes. How many times does it run in one day?', '96', 'Per hour times 24.', ['60 ÷ 15 = 4 per hour.', '4 × 24.', eq('96 runs')], check=96)
K.calc('h', 'A log grows 300 MB a day on a disk with 12 GB free. In how many days is the disk full?', '40', 'Divide.', ['12 GB = 12000 MB.', '12000 ÷ 300.', eq('40 days')], check=40)
K.calc('x', 'logrotate keeps 7 old logs of 300 MB each, compressed to 10 % of their size, plus the live log of 300 MB. How many MB is that in total?', '510', 'Old logs compressed.', ['7 × 300 × 0.1 = 210 MB.', 'Plus 300 MB live.', eq('510 MB')], check=510)

K.must('Foundations and power tools', 'Paths, ls, cd, cp, mv, rm, less, permissions in octal and umask, redirection with 2>&1, pipes with sort, uniq, cut, grep, sed, awk, find, xargs and tar.')
K.must('Scripting', 'A shebang, quoted "$@", [[ ]] tests, case, for and while read loops, functions with local, set -euo pipefail, trap, exit codes, cron with full paths and flock.')
K.must('Administration', 'sudo and groups, apt, systemctl and journalctl, df, du, lsblk, mount and fstab, LVM and rsync backups, ip, ss, ssh with keys, ufw default deny.')
K.must('Internals', 'System calls and strace, fork and exec, inodes and links, virtual memory and the OOM killer, namespaces, cgroups and capabilities, the USE method with vmstat and iostat.')
K.must('Troubleshooting', 'Look, narrow down, find the cause, fix it, prevent it. Read the log first, go bottom up for networks, check every folder for permissions, and change one thing at a time.')

T = K.topic(
    slug='course-revision', topic='course-revision',
    step=(3, 'Containers and performance', 'lx-adv-3', 'Build a container from kernel features by hand, then find out why a system is slow with the right tools and method, and finish with a full revision of the course.', 'Expert'),
    title='Course revision: the whole of Unix and Linux in one chapter', short='Course revision', badge='3.3', minutes=45, added='2026-11-24',
    lead='Bring the five parts together: the commands to know by heart, the numbers that come up in every exam, pipelines read step by step, incidents solved with tools from every chapter, and one last lab across the whole course.',
    desc='A one page map of the course, how Linux is examined (school, LPIC-1, Linux+, RHCSA, LFCS), permission digits, umask, exit codes, cron, CIDR and ports, classic pipelines, troubleshooting full disks, failed services, network and permission problems, a mixed final lab, and where to go next.',
    summary='Course map, key numbers, pipelines, incidents, final lab, next steps.',
    keywords=['revision', 'exam', 'LPIC-1', 'RHCSA', 'LFCS', 'Linux+', 'permissions', 'umask', 'exit status', 'pipelines', 'troubleshooting', 'final lab'],
    recap='<p>The course runs from the file tree and the shell, through pipes, text tools and scripts, to running a server and seeing inside the kernel. The same few numbers (permission digits, umask, exit codes, cron fields, CIDR) and pipeline patterns come back again and again. Incidents are solved by looking, narrowing down, finding the cause, fixing it and preventing it, with tools from every part.</p>')
