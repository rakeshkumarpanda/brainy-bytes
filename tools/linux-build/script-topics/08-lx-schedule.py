# Shell scripting 4.2: scheduled jobs. The five crontab fields, lists, ranges, steps, names and the @ shortcuts, the
# day-of-month or day-of-week rule, crontab -e, -l, -r and FILE, the environment cron gives a job (SHELL, PATH, HOME,
# MAILTO), the % rule, logging, /etc/crontab and /etc/cron.d with the user field, run-parts and the cron.daily folders,
# anacron, at, atq, atrm and batch, and systemd timers with OnCalendar, Persistent, RandomizedDelaySec and
# systemd-analyze calendar. Sources: crontab(1) and crontab(5) of Debian cron and of cronie, cron(8), run-parts(8),
# anacron(8) and anacrontab(5), at(1) and atd(8), systemd.timer(5), systemd.time(7), systemd-analyze(1).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('fields', 'cron: a schedule in five fields', f'''
<h3>The caretaker with the clock</h3>
<p>In a school there is a caretaker with a sheet of paper on the wall. &ldquo;6.30: heating on. Mondays 7.00: put out the bins. On the 1st of the month: read the meter.&rdquo; Every minute he glances at the clock and then at the sheet. If a line fits, he does what is written there. If none fits, he waits for the next minute. He does not think about whether it makes sense. If it is a holiday, he puts the bins out all the same.</p>
<p>On Linux this caretaker is called cron. He starts with the computer, wakes up once a minute, and goes through his sheets. A sheet is called a crontab. Every user may have one.</p>
{shape('One crontab line', """minute  hour  day-of-month  month  day-of-week  command
  30     2         *          *         *      /home/learner/backup.sh""", note='The job starts whenever the clock matches all five fields. A star means any value.')}
<p>One line is one job. In front stand five small fields for the time, and behind them the command. The five fields always come in the same order: minute, hour, day, month, day of the week. Say it aloud a few times until it has a rhythm. The star means &ldquo;no matter&rdquo;.</p>
<p>So <code>30 2 * * *</code> reads: at minute 30, at hour 2, any day, any month, any day of the week. Every night at half past two.</p>
{table(['Field', 'Allowed values', 'Example', 'Meaning of the example'], [
    ['minute', '0 to 59', '<code>30</code>', 'at minute 30'],
    ['hour', '0 to 23', '<code>9-17</code>', 'every hour from 9 to 17'],
    ['day of month', '1 to 31', '<code>1,15</code>', 'on the 1st and the 15th'],
    ['month', '1 to 12, or jan to dec', '<code>*/3</code>', 'every third month: 1, 4, 7, 10'],
    ['day of week', '0 to 7 (0 and 7 are both Sunday), or sun to sat', '<code>1-5</code>', 'Monday to Friday']])}
{table(['Symbol', 'Meaning', 'Example'], [
    ['<code>*</code>', 'every value', '<code>* * * * *</code> runs every minute'],
    ['<code>,</code>', 'a list', '<code>0 8,20 * * *</code> runs at 08:00 and 20:00'],
    ['<code>-</code>', 'a range', '<code>0 9-17 * * *</code> runs on the hour from 09:00 to 17:00'],
    ['<code>/</code>', 'a step inside a range or *', '<code>*/15 * * * *</code> runs at minutes 0, 15, 30 and 45'],
    ['<code>@daily</code> and friends', 'shortcuts: @yearly, @monthly, @weekly, @daily, @hourly', '<code>@daily</code> is <code>0 0 * * *</code>'],
    ['<code>@reboot</code>', 'once, when the cron daemon starts', 'start a helper after every boot']])}
<p>With three signs you can say almost everything. The comma lists. The dash gives a range. The slash makes steps: <code>*/15</code> in the first field means at 0, 15, 30 and 45.</p>
{play('lx-cron')}
<p>Use the animation as a translator. Type something, and it tells you in words what it means and when it would start next. You should do this with every line before you install it. Try <code>* 3 * * *</code>. Many people believe that this is &ldquo;at three o&rsquo;clock&rdquo;. It says: every minute, as long as the hour is three. So sixty times. The star in the first field is the most frequent mistake of all. If you mean &ldquo;at three&rdquo;, then write a 0 there.</p>
{note('When both day of month and day of week are restricted, cron runs the job when either one matches. <code>0 0 13 * 5</code> runs on every 13th and on every Friday, not only on Friday the 13th.', 'warn')}
<p>This rule about the two day fields goes against all common sense, so take a moment for it. All the other fields must fit together. Only these two are different. If both are filled in, one of them is enough. Friday the 13th therefore cannot be expressed in this way. You get every Friday, and every 13th as well. If you need such a thing, let the script itself check one half, or take the other tool at the end of this chapter.</p>
{note('Names work for months and days, such as mon or jan, in any case. Debian cron says in crontab(5) that ranges and lists of names are not allowed, while cronie on Fedora and RHEL accepts them. Numbers such as 1-5 work everywhere.')}
''', kw=['cron', 'crontab', 'cron syntax', 'five fields', 'minute hour day month weekday', 'cron step */15', 'cron range', '@daily', '@reboot', '@hourly', 'day of month or day of week', 'cron expression'])

K.lesson('crontab', 'Managing your crontab and the cron environment', f'''
<h3>The sheet and its pitfalls</h3>
<p>You do not edit your sheet directly but with a command of its own. It has the advantage that it checks what you have written.</p>
{cmdtable([
    ('crontab -e', 'Edit your crontab in your editor ($VISUAL or $EDITOR). cron checks the lines when you save', 'EDITOR=nano crontab -e'),
    ('crontab -l', 'List your crontab', 'crontab -l > crontab.backup'),
    ('crontab FILE', 'Replace your crontab with the lines in FILE', 'crontab jobs.cron'),
    ('crontab -', 'Replace it with lines read from standard input', '(crontab -l; echo "@daily ~/tidy.sh") | crontab -'),
    ('crontab -r', 'Remove your whole crontab, without asking', 'crontab -l > old.cron && crontab -r'),
    ('sudo crontab -u NAME -l', 'Root can list or edit the crontab of another user', 'sudo crontab -u www-data -l')])}
<p>Please look at the keyboard once. The <code>e</code> for edit and the <code>r</code> for remove lie directly beside each other. And <code>crontab -r</code> does not ask. One finger&rsquo;s width too far, and all your jobs are gone. So keep a copy: <code>crontab -l &gt; crontab.backup</code>. Best of all, put the sheet in Git as a normal file and install it from there with <code>crontab file</code>. Then you also know who changed what and when.</p>
{sample('Installing and listing a crontab (cron is not installed in the build container, so this output comes from the practice shell, which follows Debian cron)', """cat jobs.cron
crontab jobs.cron
crontab -l
echo "61 * * * * /home/learner/report.sh" | crontab -
crontab -r
crontab -l""", out=["""# m h dom mon dow command
MAILTO=""
30 2 * * * /home/learner/backup.sh >> /home/learner/backup.log 2>&1
*/10 * * * * /usr/bin/flock -n /tmp/sync.lock /home/learner/sync.sh""", "", """# m h dom mon dow command
MAILTO=""
30 2 * * * /home/learner/backup.sh >> /home/learner/backup.log 2>&1
*/10 * * * * /usr/bin/flock -n /tmp/sync.lock /home/learner/sync.sh""", """"-":1: bad minute
errors in crontab file, can't install.""", "", "no crontab for learner"]
       , note='crontab printed nothing when the install worked. Minute 61 is out of range, so cron refused the whole new file and kept the old crontab. crontab -r removed everything at once, so save a copy with crontab -l first.')}
<p>In the example you see two real lines and a wrong one. Minute 61 does not exist, and cron refuses the entire sheet and keeps the old one. That is well thought out. Half a sheet would be worse than an old one.</p>
<h3>&ldquo;But in the terminal it works&rdquo;</h3>
<p>This is the sentence that you will hear most often about cron, and perhaps will say yourself. You test your script, it runs, you enter it, and in the morning nothing has happened.</p>
<p>Remember the chapter on the environment. Every program gets a small rucksack from its parent. If you start it, it gets yours, with everything that is in your <code>.bashrc</code>. If cron starts it, it gets the caretaker&rsquo;s. And in there is almost nothing.</p>
{table(['Setting', 'Value cron gives a job', 'What to do'], [
    ['SHELL', '<code>/bin/sh</code>, not bash', 'put <code>#!/bin/bash</code> in scripts, or set <code>SHELL=/bin/bash</code> at the top of the crontab'],
    ['PATH', '<code>/usr/bin:/bin</code>', 'use full paths such as <code>/usr/local/bin/node</code>, or set PATH at the top of the crontab'],
    ['HOME, LOGNAME', 'taken from /etc/passwd', 'no .bashrc or .profile is read, so aliases and exported variables are missing'],
    ['Working folder', 'your home folder', 'use full paths, or <code>cd /srv/app || exit 1</code> first'],
    ['MAILTO', 'output is mailed to the owner of the crontab', '<code>MAILTO=""</code> turns mail off, so redirect output to a log file instead'],
    ['The % sign', 'turned into a new line, and the text after the first % becomes standard input', 'write <code>date +\\%F</code> in a crontab line, or move the command into a script']])}
{run('The same command with and without your login environment', """mkdir -p bin
printf '#!/bin/sh\\necho "hello from my own tool"\\n' > bin/hello
chmod +x bin/hello
PATH="$HOME/bin:$PATH" hello
env -i HOME="$HOME" PATH=/usr/bin:/bin SHELL=/bin/sh sh -c 'echo "PATH is $PATH"; hello; echo "status $?"'
env -i HOME="$HOME" PATH=/usr/bin:/bin sh -c '"$HOME/bin/hello"'
date +%F
printf '%s\\n' 'date +%F >> /home/learner/dates.log' 'date +\\%F >> /home/learner/dates.log'""", note='env -i started a shell with nothing but the variables given, the way cron does. The tool in your own bin folder was not found until the full path was used. The last two lines show the wrong and the right way to write a percent sign in a crontab line.')}
<p><code>env -i</code> starts something with an empty rucksack. It is a good way of testing how it will feel at night, and you do not have to wait until night for it. You see: <code>hello</code> is not found, because your own folder is missing from the PATH. With the full path it works.</p>
<p>And then the per cent sign. In a crontab line it means &ldquo;new line&rdquo;. If you write <code>date +%F</code> in there, the command is cut off after the plus. That is such an odd peculiarity that people search for hours. The solution is simple. Write nothing clever into the line. Put everything into a script, and let the line call only that. Then you have no trouble with the per cent sign, none with quotation marks, and you can test the script on its own.</p>
{note('Always redirect output in a cron line, for example <code>>> /var/log/myjob.log 2>&1</code>. Without it the output is mailed, and on a server without mail it is lost, so you never see the error.', 'warn')}
''', kw=['crontab -e', 'crontab -l', 'crontab -r', 'install crontab', 'cron environment', 'cron PATH', 'MAILTO', 'cron percent sign', 'cron job not running', 'cron log output', 'bad minute', 'flock in cron'])

K.lesson('system', 'System crontabs, cron.daily and anacron', f'''
<h3>The sheet of the house itself</h3>
<p>Besides the sheets of the residents there is also one for the house. It belongs to root, and in it stands one more piece of information: who is to do it.</p>
{table(['Place', 'Who edits it', 'Format'], [
    ['<code>crontab -e</code> (stored in /var/spool/cron)', 'each user, with the crontab command only', 'five fields, then the command'],
    ['<code>/etc/crontab</code>', 'root, with a normal editor', 'five fields, a user name, then the command'],
    ['<code>/etc/cron.d/NAME</code>', 'packages and root', 'like /etc/crontab, one file per package'],
    ['<code>/etc/cron.hourly</code>, <code>cron.daily</code>, <code>cron.weekly</code>, <code>cron.monthly</code>', 'root, by dropping in executable scripts', 'whole scripts, run by run-parts'],
    ['<code>/etc/cron.allow</code>, <code>/etc/cron.deny</code>', 'root', 'user names allowed or denied to use crontab']])}
<p>So with these files there is a sixth field between the time and the command, the name of the user. If you copy a line from your own sheet to there, it is missing, and cron takes the first word of your command for a person. In the log it then says &ldquo;bad username&rdquo;. In the other direction it is the same: it tries to run a program called <code>root</code>.</p>
{run('Real system crontab files and run-parts', """cat /etc/cron.d/e2scrub_all
mkdir -p daily
printf '#!/bin/sh\\necho "rotating logs"\\n' > daily/10-logs
printf '#!/bin/sh\\necho "cleaning caches"\\n' > daily/20-cache
cp daily/10-logs daily/backup.sh
cp daily/10-logs daily/30-old~
chmod +x daily/*
ls daily
run-parts --test daily
run-parts --report daily""", note='The package file in /etc/cron.d names root as the user before the command. run-parts runs the scripts of a folder in name order. Debian run-parts only accepts names made of letters, digits, dashes and underscores, so backup.sh and 30-old~ were skipped. A dot in the name is the classic reason a script in /etc/cron.daily never runs.')}
<p>The first file is a real one. A package brought it along when it was installed. Every package has a sheet of its own there, and if it is removed, its sheet goes too. If you set up something for the whole computer, do it in the same way: a file of your own in <code>/etc/cron.d</code>, and not one more line in the common one.</p>
<p>It is even more convenient with the folders <code>cron.daily</code>, <code>cron.weekly</code> and so on. You put a script into it, and it runs. You do not have to write down a time at all. But look at what happens in the example. There are four files in the folder, and only two run. <code>backup.sh</code> is silently passed over, because of the dot in the name. <code>run-parts</code> accepts only letters, digits, dashes and underscores. The intention is good. Leftovers from editors such as <code>30-old~</code> are not to be started by mistake. But it hits precisely the name that everyone would choose. If your script in <code>/etc/cron.daily</code> does not run, first take the <code>.sh</code> off its name.</p>
{shape('An anacron line in /etc/anacrontab', """period-in-days  delay-in-minutes  job-name      command
      1               5           cron.daily    run-parts --report /etc/cron.daily
      7              10           cron.weekly   run-parts --report /etc/cron.weekly""", note='anacron remembers the last run of each job in /var/spool/anacron. If the computer was off at the planned time, the job runs soon after the next start, after the delay.')}
<h3>If the caretaker was on holiday</h3>
<p>cron knows only now. If the computer was switched off at half past two, then half past two is over, and the job is not done. He does not make up for it. On a server that runs day and night this does not matter. On a laptop it means that the nightly backup never takes place, because at night it is lying closed in a bag.</p>
<p>For this there is <code>anacron</code>. He does not think in times of day but in intervals. &ldquo;This is to be done once a day. When was it last done? The day before yesterday? Then now.&rdquo; After switching on he waits a few minutes, so that everything does not start at once, and then does what has been left undone.</p>
''', kw=['/etc/crontab', '/etc/cron.d', 'cron.daily', 'cron.hourly', 'run-parts', 'run-parts skips dot', 'anacron', 'anacrontab', 'cron.allow', 'cron.deny', 'system crontab user field'])

K.lesson('at', 'Run once later: at, atq, atrm and batch', f'''
<h3>The note for a single time</h3>
<p>Not everything is repeated. &ldquo;Remind me at four.&rdquo; &ldquo;Restart the server tonight at eleven, when nobody is there any more.&rdquo; To make a line in the crontab for this and then to remember to take it out again would be tedious. For this there is <code>at</code>. A note that is thrown away after it has been read.</p>
{cmdtable([
    ('at TIME', 'Read commands from standard input and run them once at TIME', 'echo "./report.sh" | at 23:00'),
    ('at -f FILE TIME', 'Take the commands from a file', 'at -f deploy.sh now + 2 hours'),
    ('atq (or at -l)', 'List your waiting jobs', 'atq'),
    ('atrm N (or at -r N)', 'Remove job number N', 'atrm 4'),
    ('at -c N', 'Show the full script of job N, including the saved environment', 'at -c 4 | tail -3'),
    ('batch', 'Run the commands when the system load is low (below 1.5 by default)', 'echo "make all" | batch')])}
{table(['Time format', 'Means'], [
    ['<code>now + 10 minutes</code>', 'in 10 minutes. Units: minutes, hours, days, weeks'],
    ['<code>16:30</code> or <code>4:30pm</code>', 'the next 16:30, today or tomorrow'],
    ['<code>noon</code>, <code>midnight</code>, <code>teatime</code>', '12:00, 00:00 and 16:00'],
    ['<code>9am tomorrow</code>', 'tomorrow at 09:00'],
    ['<code>10:00 2026-12-24</code>', 'a full date. at(1) lists more forms']])}
<p>The times may be written as you would say them. <code>now + 10 minutes</code>, <code>9am tomorrow</code>, even <code>teatime</code>, and that is four in the afternoon. The person who built that in was obviously British.</p>
{sample('Queueing, listing and removing jobs (at is not installed in the build container, so this output comes from the practice shell, which follows the at package)', """echo "uptime >> /home/learner/load.log" | at now + 5 minutes
at -f nightly.sh teatime tomorrow
atq
atrm 1
atq""", out=["""warning: commands will be executed using /bin/sh
job 1 at Mon Nov 23 09:35:00 2026""", """warning: commands will be executed using /bin/sh
job 2 at Tue Nov 24 16:00:00 2026""", """1	Mon Nov 23 09:35:00 2026 a learner
2	Tue Nov 24 16:00:00 2026 a learner""", "", """2	Tue Nov 24 16:00:00 2026 a learner"""], note='at always runs the job with /bin/sh. Each job gets a number, and the letter a in atq is the queue. batch jobs go to queue b.')}
<p>There is a nice use of <code>at</code> that has saved some administrators from a night drive. You want to change the firewall of a distant server and are afraid of locking yourself out. So first you write: <code>echo "restore the old rules" | at now + 10 minutes</code>, with the proper command of course. Then you make the change. If you can still get in, you cancel the note with <code>atrm</code>. If you have locked yourself out, you drink a coffee, and after ten minutes the door is open again. It is like tying a rope before you climb down.</p>
<p><code>batch</code> is the relaxed brother. He does not ask what time it is but whether there is a lot going on, and begins when the computer has quiet.</p>
{note('Unlike cron, at keeps the working folder, the umask and almost all environment variables from the moment you queued the job. Output is mailed to you, so redirect it to a file when the system has no mail.')}
''', kw=['at command', 'run once later', 'atq', 'atrm', 'at -f', 'batch', 'at now + minutes', 'teatime', 'at -c', 'atd'])

K.lesson('timers', 'systemd timers: the modern scheduler', f'''
<h3>The caretaker with a logbook</h3>
<p>On most Linux systems today there is a second caretaker. He belongs to <code>systemd</code>, which you will get to know in the section on administration. His sheets are longer. In return he keeps a logbook, makes up for what was missed, and can be asked when he will do something next.</p>
{shape('backup.service and backup.timer in /etc/systemd/system', """# backup.service: what to run
[Unit]
Description=Nightly backup

[Service]
Type=oneshot
ExecStart=/usr/local/bin/backup.sh

# backup.timer: when to run it
[Unit]
Description=Run the nightly backup

[Timer]
OnCalendar=*-*-* 02:30:00
Persistent=true
RandomizedDelaySec=10min

[Install]
WantedBy=timers.target""", note='The timer starts the service with the same name. Persistent=true runs a missed job at the next boot, as anacron does. RandomizedDelaySec spreads the start over up to 10 minutes, so many servers do not all start at once.')}
<p>There are two files instead of one line. In the service it says what is to be done. In the timer it says when. At first that seems laborious. But this separation has a great advantage: you can start the job by hand, <code>systemctl start backup.service</code>, exactly as it will run at night, with the same user and the same small rucksack. With cron there is no simple way of doing that. You had to wait, or pretend.</p>
{table(['Timer setting', 'Meaning'], [
    ['<code>OnCalendar=Mon..Fri 09:00</code>', 'calendar times, written as weekday year-month-day hour:minute:second'],
    ['<code>OnCalendar=daily</code>', 'shortcuts: minutely, hourly, daily, weekly, monthly, yearly, quarterly'],
    ['<code>OnBootSec=5min</code>', '5 minutes after the computer starts'],
    ['<code>OnUnitActiveSec=1h</code>', '1 hour after the service last started, so it repeats'],
    ['<code>Persistent=true</code>', 'catch up a run that was missed while the computer was off'],
    ['<code>AccuracySec=1s</code>', 'how exact the start time must be. The default is 1 minute']])}
<p><code>Persistent=true</code> is anacron in one word. <code>RandomizedDelaySec</code> is politeness. If a thousand computers all fetch their updates at midnight sharp, the server that delivers them collapses. With a random delay they spread out over ten minutes. That is why schools in many towns do not all start at the same time.</p>
{run('Check calendar expressions before you use them (real systemd-analyze, counting from Monday 23 November 2026, 09:30 UTC)', """systemd-analyze calendar --base-time='2026-11-23 09:30:00 UTC' --iterations=3 'Mon..Fri 09:00' | grep -v 'From now'
systemd-analyze calendar --base-time='2026-11-23 09:30:00 UTC' --iterations=3 '*:0/15' weekly | grep -v 'From now'
systemd-analyze calendar --base-time='2026-11-23 09:30:00 UTC' --iterations=3 'Sat *-*-1..7 03:00' | grep -v 'From now'""", note='systemd-analyze shows the normalized form and the next start times, so you can test a schedule safely. The last one means the first Saturday of every month, which is hard to write in cron because of the either rule for day fields.')}
<p>This is the part that one misses with cron. You write down a time, and <code>systemd-analyze calendar</code> tells you when that would be. Look at the last example: <code>Sat *-*-1..7 03:00</code>. The weekday and the range of days have to fit together here. The first Saturday of the month, in one line, and underneath the next three dates as proof. No thinking about it, no hoping.</p>
{cmdtable([
    ('sudo systemctl daemon-reload', 'Read new or changed unit files', 'sudo systemctl daemon-reload'),
    ('sudo systemctl enable --now NAME.timer', 'Start the timer now and at every boot', 'sudo systemctl enable --now backup.timer'),
    ('systemctl list-timers', 'All timers with their next and last run', 'systemctl list-timers --all'),
    ('journalctl -u NAME.service', 'The output and logs of every run', 'journalctl -u backup.service --since today'),
    ('sudo systemctl start NAME.service', 'Run the job once by hand, to test it', 'sudo systemctl start backup.service'),
    ('systemctl --user ...', 'Timers for your own account, in ~/.config/systemd/user', 'systemctl --user enable --now notes.timer')])}
<p>With <code>systemctl list-timers</code> you see all of them, with last time and next time. Do that on your own computer. There are more than you think, and you have never noticed any of them.</p>
<h3>Which one should you take</h3>
<p>If it is a small thing on a single computer, <code>crontab -e</code> is finished in one minute, and everybody understands it. If it matters that it runs, if somebody has to be able to find out afterwards whether it ran, or if the computer is not always on, take a timer. Both are there and both will remain. It is no shame to use cron in 2027, and no achievement to use a timer.</p>
''', kw=['systemd timer', 'OnCalendar', 'Persistent=true', 'RandomizedDelaySec', 'OnBootSec', 'OnUnitActiveSec', 'systemd-analyze calendar', 'systemctl list-timers', 'timers.target', 'journalctl -u', 'cron vs systemd timer'])

K.lesson('levels', 'Scheduled jobs from school to research', f'''
<h3>Four questions before the first night</h3>
<p>Before you let something loose on the night, answer four questions. You will find them, in one form or another, in every company that has learned from its mistakes.</p>
<p>What happens if it is still running when the next one starts? With <code>flock</code> you prevent two at once.</p>
<p>What happens if it fails? If the answer is &ldquo;nothing&rdquo;, then nobody will know. The output has to go into a log, and somebody has to be told.</p>
<p>What happens if it does not run at all? This question is the one that is most often forgotten. A failure sends a message. But a job that never starts cannot report anything. The caretaker is ill, and it is precisely he who should have reported it. For this there is the opposite method: the job sends a small sign of life every time it has succeeded, and somewhere else somebody is waiting for this sign and raises the alarm if it does not come. People call it a heartbeat or a dead man&rsquo;s switch. In trains there is a pedal that works in the same way.</p>
<p>What happens on the night when the clocks change? In spring half past two does not exist in many countries. In autumn it happens twice. Debian&rsquo;s cron deals with this sensibly in most cases, but it is easier not to need the sensibleness. Put nothing between one and three at night. Or let the server run in UTC, where there is no summer time.</p>
{ladder(
    '<p>cron runs jobs again and again at fixed times, written as five fields: minute, hour, day of month, month and day of week. at runs a job once, later. Always use full paths and send the output to a log file.</p>',
    '<p>Prefer one script per job, with set -euo pipefail, a lock with flock -n so runs never overlap, and output redirected with <code>>> log 2>&1</code>. Remember the small environment, the % rule, the either rule for day fields, and that crontab -r removes everything. anacron or Persistent=true catches runs missed while the machine was off.</p>',
    '<p>cron uses the local time zone of the system, so a job set inside the hour that summer time skips or repeats needs care. cron(8) explains how your cron handles such clock changes, and many teams keep servers on UTC to avoid the question. systemd timers add RandomizedDelaySec against the thundering herd, where many machines start the same job at the same moment, and AccuracySec lets systemd group wake ups to save power. Monitoring a job means checking that it ran, not only that it did not fail, for example with a heartbeat that the last step sends.</p>',
    '<p>Distributed schedulers such as Kubernetes CronJobs keep the cron syntax but add a concurrency policy (Allow, Forbid or Replace) and a deadline for late starts. Workflow engines such as Apache Airflow describe jobs as graphs with dependencies, retries and backfills of missed intervals. Research on large clusters, such as Google’s Borg papers, studies how batch jobs with flexible start times fill the gaps left by services that must answer at once.</p>')}
{scene('the report that ran at the wrong time', '<p>A team scheduled <code>0 0 1-7 * 1</code>, hoping for a report on the first Monday of each month. It ran on the 1st to the 7th of every month and on every Monday, because cron runs the job when either day field matches. The fix keeps <code>0 0 * * 1</code> and adds <code>[ "$(date +\\%d)" -le 07 ] || exit 0</code> at the start, or moves the job to a timer with <code>OnCalendar=Mon *-*-1..7 00:00</code>, which systemd-analyze confirms before it goes live.</p>')}
<h3>A second example: the bells of the old chapel</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On an old farm in the south of Jutland, which can be visited, the bells of a small chapel are rung by a motor, at noon and at closing time. Behind it is a computer the size of a matchbox with two lines in the crontab. <code>0 12 * * *</code> and <code>0 17 * * *</code>.</p>
<p>For two years everything is fine. Then a visitor complains politely that on Good Friday at noon, in the middle of the devotions, the bells rang, although on this day they are silent by tradition. Mads writes a third line. Two weeks later the closing time changes to six for the summer. He changes the second. In September he forgets to change it back.</p>
<p>In winter he sits down and thinks about it anew. The line is not the right place for knowledge about opening times. So the sheet now says only one thing: every hour on the hour, <code>ring.sh</code>. And the script looks in a small table, with date, from, to, bells yes or no. The table is looked after by the woman in the office who also makes the poster with the opening times. It is a spreadsheet that she can edit herself.</p>
<p>He gives the script two more things. A line in the log with each decision, &ldquo;17:00, summer, not yet closing time, silent&rdquo;. And an option <code>-t</code> with which it can be asked for another date and another time and then only says what it would do. So on a Tuesday in January he can check whether it will be silent on Good Friday.</p>
<p>The timetable is simple now, the knowledge is where it is looked after, and everything can be tried out beforehand. For something that runs without supervision there is hardly a better plan.</p>
<h3>A wrong belief: once it is entered, it is done</h3>
<p>A job that runs at night is the beginning and not the end. The disk gets full. The certificate expires. The folder is renamed. The person who set it up leaves the company. After two years there are jobs on many servers of which nobody knows any more what they are for, and nobody dares to switch them off. So write above every line a comment with three things: what it is for, who is responsible, and since when. And look through your sheet once a year, as you look through the fridge.</p>
''', kw=['cron best practices', 'flock -n cron', 'daylight saving cron', 'UTC servers', 'thundering herd', 'heartbeat monitoring', 'Kubernetes CronJob', 'Apache Airflow', 'first Monday of month cron'])

K.lesson('practice', 'Practice: schedule jobs in the practice shell', f'''
<h3>Your turn</h3>
<p>Now you write a sheet yourself. The practice shell checks every line as strictly as the real one, but nothing really runs later. So you can also make mistakes on purpose, and you should. Enter a minute 75 and read the message. If you have seen it once in peace, you will recognise it when you are in a hurry.</p>
{lab('Schedule a backup and a one-off reminder', [
    ('Write a crontab line into the file jobs.cron that runs $HOME/backup.sh every day at 02:30.', 'echo "30 2 * * * $HOME/backup.sh" > jobs.cron', [{'has': ['jobs.cron', '30 2 * * * ']}]),
    ('Install jobs.cron as your crontab.', 'crontab jobs.cron', [{'exists': '/var/spool/cron/crontabs/learner'}]),
    ('List your crontab to check it.', 'crontab -l', [{'cmd': r'crontab\s+-l'}, {'out': '30 2'}]),
    ('Try to install a line with minute 75 from standard input, and read the error.', 'echo "75 * * * * date" | crontab -', [{'out': 'bad minute'}]),
    ('Queue the command date to run once in 10 minutes with at.', 'echo date | at now + 10 minutes', [{'cmd': r'\bat\s+now\s*\+\s*10\s*min'}]),
    ('List the waiting at jobs.', 'atq', [{'cmd': r'^\s*(atq|at\s+-l)\b'}, {'out': 'learner'}]),
    ('Remove job 1 from the queue.', 'atrm 1', [{'cmd': r'^\s*(atrm|at\s+-[rd])\s+1\b'}]),
    ('Remove your whole crontab.', 'crontab -r', [{'gone': '/var/spool/cron/crontabs/learner'}, {'cmd': r'crontab\s+-r'}])])}
<h3>What you should take with you</h3>
<ul><li>Five fields: minute, hour, day, month, day of the week. Then the command.</li><li>For &ldquo;at three o&rsquo;clock&rdquo; there is a 0 in the first field and not a star.</li><li>cron has a small rucksack: <code>/bin/sh</code>, a short PATH, no <code>.bashrc</code>. Write full paths, or put everything in a script.</li><li>Always collect the output: <code>&gt;&gt; file.log 2&gt;&amp;1</code>. And keep a copy of your crontab.</li><li><code>at</code> for once, <code>anacron</code> or <code>Persistent=true</code> for computers that are not always on.</li><li>A systemd timer keeps a log, can be tested and tells you when it will run next.</li><li>Think of the job that does not run at all.</li></ul>
<p>Something for today: think of a thing on your computer that you ought to do regularly and always forget, a backup for instance, or tidying up the folder with the downloads. Write the script for it with what you have learned in this section. Test it with <code>env -i</code>. Then enter it, and look in the log tomorrow. It will then be the first work that your computer does for you while you are asleep.</p>
''', kw=['practice cron', 'crontab exercise', 'at exercise', 'install crontab', 'atq atrm practice'])

K.quiz('e', 'Which field comes first in a crontab line?', ['hour', 'minute', 'day of week', 'month'], 1, 'Smallest unit first.', 'minute hour day-of-month month day-of-week.')
K.quiz('e', 'What does <code>30 2 * * *</code> mean?', ['Every 30 minutes', 'At 02:30 every day', 'On 30 February', 'At 30:02'], 1, 'Minute 30, hour 2.', 'Every day at 02:30.')
K.quiz('e', 'Which command lists your crontab?', ['crontab -e', 'crontab -l', 'crontab -r', 'cron -list'], 1, 'l for list.', 'crontab -l prints it.')
K.quiz('e', 'Which command runs a job only once, later?', ['cron', 'at', 'watch', 'sleep'], 1, 'At a time.', 'at queues a one-off job.')
K.quiz('m', 'What does <code>*/15</code> in the minute field mean?', ['Minute 15 only', 'Minutes 0, 15, 30 and 45', 'Every 15 hours', '15 times a minute'], 1, 'A step.', 'Steps through 0 to 59 by 15.')
K.quiz('m', 'Which day-of-week values mean Sunday?', ['1 only', '0 and 7', '6 and 7', '7 only'], 1, 'Two values.', 'Both 0 and 7 are Sunday.')
K.quiz('m', 'A script works in the terminal but not from cron, with "command not found". The likely cause?', ['cron is broken', 'cron uses a short PATH of /usr/bin:/bin', 'The script is too long', 'cron needs sudo'], 1, 'The environment.', 'Use full paths or set PATH.')
K.quiz('m', 'Why can <code>date +%F</code> break inside a crontab line?', ['date is not allowed', 'cron turns % into a new line', 'cron has no date', 'F is a bad option'], 1, 'Percent is special.', 'Write a backslash before %, or use a script.')
K.quiz('m', 'What extra field do /etc/crontab and /etc/cron.d files have?', ['A password', 'The user that runs the command', 'The year', 'A priority'], 1, 'Whose job.', 'A user name after the five time fields.')
K.quiz('m', 'Why might /etc/cron.daily/backup.sh never run on Debian?', ['Daily is too often', 'run-parts skips names that contain a dot', 'It must be in cron.d', 'It needs a .cron ending'], 1, 'The name.', 'Only letters, digits, - and _ are accepted.')
K.quiz('h', 'What does <code>0 0 13 * 5</code> do?', ['Runs only on Friday the 13th', 'Runs on every 13th and on every Friday', 'Never runs', 'Runs on 5 March'], 1, 'Two day fields.', 'cron uses either one when both are set.')
K.quiz('h', 'Which tool catches up jobs missed while a laptop was switched off?', ['atq', 'anacron', 'crontab -r', 'run-parts'], 1, 'Not always on.', 'anacron remembers the last runs.')
K.quiz('h', 'In a systemd timer, what does Persistent=true do?', ['Keeps the service running', 'Runs a missed start at the next boot', 'Makes the timer survive deletion', 'Turns off logging'], 1, 'Missed runs.', 'It catches up after downtime.')
K.quiz('h', 'Which command shows the next times an OnCalendar expression fires?', ['systemctl cat', 'systemd-analyze calendar', 'journalctl -u', 'crontab -l'], 1, 'Analyze.', 'systemd-analyze calendar EXPR.')
K.quiz('x', 'Which line stops two runs of a cron job from overlapping?', ['<code>*/5 * * * * nice ./sync.sh</code>', '<code>*/5 * * * * flock -n /tmp/sync.lock ./sync.sh</code>', '<code>*/5 * * * * ./sync.sh &amp;</code>', '<code>*/5 * * * * at now ./sync.sh</code>'], 1, 'A lock.', 'flock -n exits if the lock is taken.')

K.calc('e', 'How many times a day does <code>0 * * * *</code> run?', '24', 'Minute 0 of every hour.', ['It runs once an hour.', 'There are 24 hours.', eq('24')], check=24)
K.calc('e', 'How many times an hour does <code>*/10 * * * *</code> run?', '6', 'Minutes 0, 10, 20, 30, 40, 50.', ['Count the steps from 0 to 59.', '0, 10, 20, 30, 40, 50.', eq('6')], check=6)
K.calc('m', 'How many times a day does <code>*/15 9-17 * * *</code> run?', '36', '9 hours, 4 times each.', ['Hours 9 to 17 are 9 hours.', 'Each hour has minutes 0, 15, 30, 45.', eq('9 × 4 = 36')], check=36)
K.calc('m', 'How many times a week does <code>0 8,20 * * 1-5</code> run?', '10', 'Twice a day, five days.', ['8:00 and 20:00 is 2 a day.', 'Monday to Friday is 5 days.', eq('2 × 5 = 10')], check=10)
K.calc('h', 'In a 30-day month starting on a Monday, how many days does <code>0 0 1-7 * 1</code> run?', '11', 'Either rule.', ['Days 1 to 7 give 7 days.', 'Mondays are 1, 8, 15, 22 and 29, and day 1 is counted already, so 4 more.', eq('7 + 4 = 11')], check=11)
K.calc('h', 'A timer has RandomizedDelaySec=10min and OnCalendar=02:30. What is the latest start, in minutes after 02:00?', '40', 'Up to 10 minutes late.', ['The planned start is 02:30.', 'The delay adds up to 10 minutes.', eq('30 + 10 = 40')], check=40)

K.must('Five fields', 'minute hour day-of-month month day-of-week, then the command. * any, , list, - range, / step, @daily and @reboot shortcuts.')
K.must('Either rule', 'When both day of month and day of week are set, cron runs the job when either matches.')
K.must('crontab', 'crontab -e edits, -l lists, FILE installs, -r removes everything without asking. A bad line refuses the whole file.')
K.must('Environment', 'SHELL=/bin/sh, PATH=/usr/bin:/bin, no .bashrc. Use full paths, redirect output to a log, escape % in crontab lines.')
K.must('Other schedulers', 'at, atq and atrm for one-off jobs, anacron for machines that are switched off, systemd timers with OnCalendar and Persistent=true.')

T = K.topic(
    slug='scheduling', topic='scheduling',
    step=(4, 'Robust and scheduled scripts', 'lx-script-4', 'Write scripts that fail safely, clean up after themselves, are easy to debug, and run on a schedule with cron, at and systemd timers.', 'Advanced'),
    title='Scheduled jobs: cron, at and systemd timers', short='Scheduled jobs', badge='4.2', minutes=55, added='2026-11-23',
    lead='Run scripts on a schedule with cron and read every crontab field, avoid the traps of the cron environment, use the system cron folders and anacron, queue one-off jobs with at, and write systemd timers checked with systemd-analyze.',
    desc='The five crontab fields with lists, ranges, steps, names and @ shortcuts, the either rule for day fields, crontab -e, -l, -r and FILE, the cron environment with SHELL, PATH and MAILTO, the % rule and logging, /etc/crontab and /etc/cron.d with the user field, run-parts and its name rules, anacron, at, atq, atrm and batch, and systemd timers with OnCalendar, Persistent, RandomizedDelaySec, list-timers and systemd-analyze calendar.',
    summary='crontab fields and rules, the cron environment, system cron folders and anacron, at and batch, systemd timers.',
    keywords=['cron', 'crontab', 'at', 'atq', 'batch', 'anacron', 'run-parts', 'systemd timer', 'OnCalendar', 'systemd-analyze'],
    recap='<p>A crontab line has five time fields and a command, and day fields use the either rule. cron gives jobs a small environment, so use full paths and log the output. System cron folders run through run-parts, anacron catches missed runs, at runs a job once, and systemd timers add logs and catch up, tested with systemd-analyze calendar.</p>')
