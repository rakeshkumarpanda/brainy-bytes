# Power tools 4.1: processes, jobs and signals. PID and PPID, fork and exec, process states, /proc, ps, top, pgrep,
# signals (HUP INT QUIT KILL TERM STOP TSTP CONT), kill, pkill, killall, exit status 128+N, job control with &,
# Ctrl+Z, jobs, fg, bg, wait, nohup and disown, nice and renice. Sources: bash(1) JOB CONTROL and SIGNALS sections,
# signal(7), ps(1) and top(1) from procps-ng, kill(1), pgrep(1), nohup(1) and nice(1) from GNU coreutils,
# proc(5), fork(2), execve(2), sched(7).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('what', 'What a process is', f'''
<h3>The recipe and the cooking</h3>
<p>On the shelf stands a cookery book. In it is a recipe for soup. The recipe does not do anything. It is not warm, it does not smell, nobody can be fed with it. Only when somebody goes into the kitchen, takes a pot, puts the book beside it and begins does something come into being: a cooking that is going on right now. It has a pot, ingredients, a cook, and a place at which it has arrived. And from the same recipe three people can cook soup at the same time in three kitchens.</p>
<p>A program is the recipe. It lies as a file on the disk and does nothing. A process is the cooking. It has memory of its own, files that are open, an owner, and a place at which it has arrived. If you open three terminal windows, bash is on the disk only once, but three bash processes are running.</p>
<p>So that they can be told apart, every process gets a number, the PID. And every process, except for the very first, was started by another one. That one is its parent, and the number of the parent is the PPID. In this way all processes of a computer form one large family tree, with a single ancestor at the top.</p>
{steps('How the shell starts a command', [
    'You type sleep 5 and press Enter.',
    'bash calls fork(), which makes a copy of itself. The copy is the child, with a new PID.',
    'The child calls execve() to replace itself with the program /usr/bin/sleep. The PID stays the same.',
    'The parent bash waits. When the child exits, bash collects its exit status into $? and shows the prompt.'])}
<p>This is one of the strangest and at the same time most important ideas in Unix, so take a moment over it. If you type <code>sleep 5</code>, the shell does not simply start sleep. It first makes a copy of itself. For the blink of an eye there are two shells. Then the copy throws away everything that it was and becomes sleep. The original waits.</p>
<p>Why so complicated? Because in the short moment between copying and transforming the copy can still prepare something. It can redirect its output into a file. It can become another user. It can change the folder. All the arrows and pipes from the first chapters of this section are laid out in exactly this moment. The program that comes afterwards then finds everything ready and does not notice that anything was arranged.</p>
{table(['State letter', 'Meaning'], [
    ['<code>R</code>', 'running, or ready to run on a CPU'],
    ['<code>S</code>', 'sleeping, waiting for something (input, a timer, the network)'],
    ['<code>D</code>', 'uninterruptible sleep, usually waiting for a disk'],
    ['<code>T</code>', 'stopped, for example by Ctrl+Z'],
    ['<code>Z</code>', 'zombie: finished, but the parent has not collected its exit status yet']])}
<p>Do not be alarmed if you see that nearly all processes are in state S, sleeping. This is normal and healthy. A web server without visitors sleeps. Your editor sleeps between two keystrokes. Of three hundred processes on a computer there are often only one or two that are really calculating.</p>
<p>One state has a creepy name, Z for zombie. It is harmless. A process has finished, but its parent has not yet asked how it went. So the kernel keeps a small note with the result. The process itself is long gone. It is like a finished exam that is lying in the office and that nobody has collected. Only if there are thousands of them is something wrong, and then it is with the parent.</p>
{run('Looking at your own process', """echo "this shell is PID $$"
grep -E '^(Name|State|PPid|Threads)' /proc/$$/status
sleep 30 &
ps -o pid,ppid,stat,comm -p $$,$!
kill $!""", note='$$ is the PID of the current shell and $! the PID of the last background job. Every running process has a folder /proc/PID full of live information from the kernel. The numbers change on every run.')}
<p><code>$$</code> is the number of the shell in which you are sitting. <code>$!</code> is the number of what you last sent into the background. And notice the folder <code>/proc/</code>. Every running process has one there, and in it you can read what it is doing at the moment. No file in it is really on a disk. The kernel writes the answer at the moment you ask.</p>
<p>The two lines at the end show the family: bash with its number, and sleep, whose PPID is exactly this number.</p>
{note('The first process, PID 1, is started by the kernel at boot. On most current distributions it is systemd. It adopts orphans: when a parent dies first, its children get PID 1 as their new parent.', 'tip')}
''', kw=['process', 'program', 'PID', 'PPID', 'fork', 'exec', 'process state', 'zombie', '/proc', '$$', 'init', 'systemd'])

K.lesson('watch', 'Watching processes: ps, top and pgrep', f'''
<h3>A look into the kitchen</h3>
<p>There are two ways of finding out what is going on in a kitchen. You can take a photo through the window. Or you can stay there and watch. <code>ps</code> is the photo. <code>top</code> is the watching.</p>
{cmdtable([
    ('ps', 'Processes of this terminal', 'ps'),
    ('ps aux', 'Every process with owner, CPU, memory and state (BSD style options, no dash)', 'ps aux | grep nginx'),
    ('ps -ef', 'Every process with its parent PID (POSIX style)', 'ps -ef | less'),
    ('ps -o COLS', 'Choose the columns', 'ps -o pid,ppid,ni,stat,cmd'),
    ('ps -p PID', 'One process by number', 'ps -p 1 -o comm'),
    ('ps -u USER', 'Processes of one user', 'ps -u www-data'),
    ('top', 'Live view sorted by CPU (q quits, k kills, M sorts by memory)', 'top'),
    ('pgrep NAME', 'PIDs of processes whose name matches', 'pgrep -l nginx'),
    ('pstree', 'The family tree of processes', 'pstree -p')])}
{sample('ps aux on a small web server', 'ps aux', """USER         PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
root           1  0.0  0.1 167700 13020 ?        Ss   Nov20   0:09 /sbin/init
root         412  0.0  0.1  15428  8960 ?        Ss   Nov20   0:00 sshd: /usr/sbin/sshd -D
root         905  0.0  0.0  55224  1580 ?        Ss   Nov20   0:00 nginx: master process /usr/sbin/nginx
www-data    1200  0.1  0.1  55888  5652 ?        S    Nov20   2:41 nginx: worker process
learner     2001  0.0  0.0  10012  5300 pts/0    Ss   09:30   0:00 -bash
learner     2405  0.0  0.0   9236  3612 pts/0    R+   09:42   0:00 ps aux""", note='VSZ is virtual memory and RSS the memory really in RAM, both in KiB. A question mark under TTY means a background service with no terminal. In STAT, s marks a session leader and + a process in the foreground.')}
<p>Let us read this photo together, since you will see it often. The first line is process 1, the ancestor. <code>Ss</code> means: sleeping, and head of a group. The second is the service that receives people who connect from outside. The third is a web server, and notice that it occurs twice. The master belongs to root, the worker to <code>www-data</code>. The master is allowed to open the door that only root may open, and then it lets somebody with few rights do the work with the public. If the worker is attacked, the attacker has only a small key in his hand.</p>
<p>In the last two lines you are looking at yourself: your shell, and the <code>ps</code> that has just taken this photo. It is on the picture too.</p>
<p>The two columns with memory deserve a warning. VSZ is what a process has had promised to it. RSS is what it really occupies at the moment. If you see 20 gigabytes under VSZ for a browser, do not be alarmed. Look at RSS.</p>
{sample('top, the first lines', 'top', """top - 09:42:10 up 3 days,  2:41,  1 user,  load average: 0.42, 0.35, 0.30
Tasks: 112 total,   1 running, 111 sleeping,   0 stopped,   0 zombie
%Cpu(s):  1.3 us,  0.3 sy,  0.0 ni, 98.3 id,  0.0 wa,  0.0 hi,  0.0 si,  0.0 st
MiB Mem :   7859.4 total,   5120.6 free,   1210.3 used,   1528.5 buff/cache""", note='Load average is the average number of processes running or waiting to run over 1, 5 and 15 minutes. On a 4 core machine a load of 4 means fully busy. us is time in programs, sy in the kernel, id idle and wa waiting for disks.')}
<p><code>top</code> renews itself every three seconds. The most important number stands at the top right: load average. It says how many processes on average wanted to calculate, over the last 1, 5 and 15 minutes. Think of the tills in a supermarket. If four tills are open and four people are standing there, everybody is being served and nobody waits. Load 4 with 4 cores. If there are twelve standing there, eight are waiting. So the number says nothing at all without the number of tills. You can find out how many you have with <code>nproc</code>.</p>
<p>And the three numbers together tell you the direction. <code>8, 4, 2</code> means: it is getting worse at the moment. <code>2, 4, 8</code> means: the worst is over.</p>
<p>In the third line, look at <code>wa</code>. It stands for waiting for the disk. If the computer is slow, but <code>us</code> and <code>sy</code> are small and <code>wa</code> is large, then the processor is not to blame at all. It is standing around with folded arms, waiting for the disk to deliver.</p>
<p>Inside top a few keys are enough. <code>P</code> sorts by processor, <code>M</code> by memory, <code>1</code> shows every core on its own, <code>q</code> ends it. If <code>htop</code> is installed, take that. It shows the same with bars and colours, and you can scroll in it.</p>
{note('ps aux | grep nginx also finds the grep command itself. pgrep nginx avoids that, and pgrep -a shows the full command lines.', 'tip')}
''', kw=['ps', 'ps aux', 'ps -ef', 'ps -o', 'top', 'htop', 'pgrep', 'pstree', 'load average', 'RSS', 'VSZ', 'STAT'])

K.lesson('signals', 'Signals: asking and forcing processes to stop', f'''
<h3>Knock, ring, break down the door</h3>
<p>You want the neighbour to turn the music down. First you knock. If he does not hear it, you ring. If water is running out from under his door and nobody answers, the fire brigade breaks the door open. There is a sequence, and everybody understands why one does not start with the axe.</p>
<p>In Linux you speak to a running process with signals. A signal is a small message with a number. The best known command for this is called <code>kill</code>, and the name is unfortunate. It does not necessarily kill. It sends something.</p>
{table(['Number', 'Name', 'Sent by', 'Default action'], [
    ['1', 'SIGHUP', 'the terminal closing, or kill -HUP', 'end. Many services reload their config on it'],
    ['2', 'SIGINT', 'Ctrl+C', 'end'],
    ['3', 'SIGQUIT', 'Ctrl and the backslash key', 'end and write a core dump'],
    ['9', 'SIGKILL', 'kill -9', 'end at once, cannot be caught'],
    ['15', 'SIGTERM', 'kill (the default)', 'end, the polite request'],
    ['18', 'SIGCONT', 'fg, bg, kill -CONT', 'continue a stopped process'],
    ['19', 'SIGSTOP', 'kill -STOP', 'stop, cannot be caught'],
    ['20', 'SIGTSTP', 'Ctrl+Z', 'stop, can be caught']])}
{cmdtable([
    ('kill PID', 'Send SIGTERM', 'kill 4211'),
    ('kill -9 PID', 'Send SIGKILL, the last resort', 'kill -9 4211'),
    ('kill -HUP PID', 'Send a named signal (also -s HUP or -1)', 'sudo kill -HUP $(pgrep -o nginx)'),
    ('kill -l', 'List signal names and numbers', 'kill -l 9'),
    ('pkill NAME', 'Signal every process whose name matches', 'pkill -u asha firefox'),
    ('killall NAME', 'Signal processes with exactly this name', 'killall -TERM node')])}
<p>The two that matter most are 15 and 9. SIGTERM, number 15, is the knock. &ldquo;Please finish.&rdquo; The program receives it, can save its file, close its connections, clear up and go. This is what <code>kill</code> sends if you do not say anything else.</p>
<p>SIGKILL, number 9, is the axe. The program does not receive it at all. The kernel takes it off the stage in the middle of the sentence. The half written file remains half written. A lock that it had put up stays up, and at the next start it says &ldquo;already running&rdquo;. That is why it is such a bad habit to write <code>kill -9</code> straight away. It always works, and you only find out later what it cost.</p>
<p>And SIGINT, number 2, is Ctrl+C. You have been sending signals all the time without knowing it.</p>
{run('Signals and exit statuses', """kill -l | head -3
kill -l 9
sleep 30 & echo "started $!"
kill $!
wait $!; echo "exit status $?"
sleep 30 &
kill -9 $!
wait $!; echo "exit status $?"
kill -l 137""", note='A process killed by signal N ends with exit status 128 + N: 143 for SIGTERM (15) and 137 for SIGKILL (9). kill -l turns such a status back into a name.')}
<p>Look at the two endings. After the normal kill the status is 143. After <code>-9</code> it is 137. Behind this is a simple sum: 128 plus the number of the signal. 128 + 15 = 143, 128 + 9 = 137. If you ever read in a log &ldquo;exited with code 137&rdquo;, you know at once: somebody with an axe was here. Very often this somebody was the kernel itself, because the memory had run out. With containers you will come across this number particularly often.</p>
{steps('Stopping a stuck program the right way', [
    'Try Ctrl+C in its terminal first (SIGINT).',
    'From another terminal, find the PID with pgrep -a NAME, then send kill PID (SIGTERM) and give it a few seconds.',
    'Only if it is still there, use kill -9 PID. It cannot save files or remove lock files, so expect some cleanup.',
    'A process in state D (waiting for a disk) ignores even SIGKILL until the disk answers. Look at the storage, not the process.'])}
<p>The fourth step describes a rare and maddening case. A process waits for a disk or a network drive that does not answer. In this state it listens to nobody, not even to signal 9. You cannot break down the door, because he is not in the flat at the moment. He is standing in the cellar holding a cable. The only thing that helps is to bring the storage back.</p>
<h3>A second example: the print job that was stuck</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a copy shop in Bayonne a small Linux computer drives the large printer. On a Friday at five to six nothing comes out any more. Ten people are waiting for their dissertations. The first idea of the student at the counter is to pull the plug.</p>
<p>Maialen, who set the thing up, is on the telephone. "Type <code>pgrep -a print</code>.&ldquo; There is one, number 4120, and it has been running for forty minutes. &rdquo;Now <code>ps -o pid,stat,etime,cmd -p 4120</code>.&ldquo; The state is S, so it is sleeping, and it is waiting for something. &rdquo;Good. <code>kill 4120</code>, and count to ten.&ldquo; In the log appears &rdquo;received SIGTERM, closing job 88, releasing printer". The queue moves on. Job 89 begins to print.</p>
<p>If they had taken <code>-9</code>, the printer would have remained locked, because the program would not have been able to release it. If they had pulled the plug, the queue would have been empty, and ten people would have had to hand in their files again. The knock was enough, and it took ten seconds.</p>
<p>On Monday Maialen looks at what job 88 was. A file with a drawing in it that was three metres wide. It now gets a limit.</p>
''', kw=['signal', 'kill', 'kill -9', 'SIGTERM', 'SIGKILL', 'SIGINT', 'SIGHUP', 'SIGSTOP', 'SIGCONT', 'Ctrl+C', 'pkill', 'killall', 'exit status 143', '128+N'])

K.lesson('jobs', 'Job control: &, Ctrl+Z, fg, bg and nohup', f'''
<h3>One pot at the front, two at the back</h3>
<p>On a cooker you stir one pot. That is the one in front of you. The others simmer on the back plates. If the soup only needs time, you push it to the back and use the front plate for something else. If you want to taste it, you fetch it to the front again.</p>
<p>The shell works in the same way. One command is in the foreground. It gets your keystrokes, and the shell waits for it. Any number of others may run in the background.</p>
{cmdtable([
    ('CMD &', 'Start in the background, the prompt returns at once', 'sleep 300 &'),
    ('Ctrl+Z', 'Stop the foreground job (SIGTSTP)', 'press it while vim or a long copy runs'),
    ('jobs', 'List this shell’s jobs (+ current, - previous)', 'jobs -l'),
    ('fg %N', 'Bring job N to the foreground', 'fg %1'),
    ('bg %N', 'Continue a stopped job in the background', 'bg %1'),
    ('kill %N', 'Signal a job by number instead of PID', 'kill %2'),
    ('wait', 'Wait for background jobs to finish', 'wait'),
    ('nohup CMD &', 'Keep running after you log out, output goes to nohup.out', 'nohup ./backup.sh &'),
    ('disown %N', 'Remove a running job from the shell, so logging out does not send it SIGHUP', 'disown %1')])}
{play('lx-jobs')}
<p>Type the commands from the animation and watch the state column. Ctrl+Z is written there as <code>kill -STOP</code>, since a page in the browser cannot catch the key combination. Watch how a stopped job is not finished. It stands still like a film on pause. The film goes on with <code>bg</code> or <code>fg</code>.</p>
{sample('An interactive session', """sleep 300 &
sleep 600
jobs
bg %2
fg %1""", ['[1] 2400', """^Z
[2]+  Stopped                 sleep 600""", """[1]-  Running                 sleep 300 &
[2]+  Stopped                 sleep 600""", '[2]+ sleep 600 &', 'sleep 300'], note='The second sleep ran in the foreground until Ctrl+Z (shown as ^Z) stopped it. bg let it continue in the background, and fg %1 brought the first job forward, so the shell waits for it.')}
<p>The most frequent situation in life is this one. You start something and forget the <code>&amp;</code> at the end. It is running, it is taking an hour, and your terminal is blocked. You do not need to break it off. Press Ctrl+Z, and it stops. Type <code>bg</code>, and it goes on in the background. You have your prompt back, and not a second of the work has been lost.</p>
<p>The reverse also happens. You press Ctrl+Z by mistake in the editor, suddenly you see the prompt, and your text seems to be gone. It is not gone. <code>fg</code> brings it back. If you remember only one thing from this lesson, let it be this.</p>
{lab('Drive some jobs', [
    ('Start <code>sleep 300</code> in the background.', 'sleep 300 &', [{'cmd': r'sleep\s+300\s*&\s*$'}, {'out': '^\\[1\\] \\d+'}]),
    ('List the jobs of this shell.', 'jobs', [{'cmd': r'^jobs'}, {'out': 'Running\\s+sleep 300'}]),
    ('Stop job 1 with the STOP signal, as Ctrl+Z would.', 'kill -STOP %1', [{'cmd': r'kill\s+-(STOP|19|SIGSTOP|TSTP|20)'}, {'out': 'Stopped'}]),
    ('Let job 1 continue in the background.', 'bg %1', [{'cmd': r'^bg'}, {'out': 'sleep 300 &'}]),
    ('Find the process IDs of nginx without using ps.', 'pgrep nginx', [{'cmd': r'^pgrep'}, {'out': '905'}]),
    ('End job 1 politely with SIGTERM.', 'kill %1', [{'cmd': r'^kill\s+(-TERM\s+|-15\s+)?%1'}, {'out': 'Terminated'}]),
    ('Show the processes of your terminal.', 'ps', [{'cmd': r'^ps'}, {'out': 'bash'}])])}
{note('Closing a terminal sends SIGHUP to its shell, which passes it on to its jobs. Use nohup, disown, or better a terminal multiplexer such as tmux or screen for long work over ssh, so a dropped connection does not kill it.', 'warn')}
<h3>Leaving without it stopping</h3>
<p>The second frequent situation: you are working on a distant computer over ssh and start something that takes three hours. Then the train goes into a tunnel. The connection breaks off, and with it goes your work, because the shell, on saying goodbye, sends all its children the signal &ldquo;the telephone has been hung up&rdquo;.</p>
<p>The best answer to this is <code>tmux</code>. It is a terminal that lives on the distant computer and that you merely look at. If the connection breaks, it goes on living. You connect again, type <code>tmux attach</code>, and everything is there as you left it, including the cursor in the middle of the line. Three commands are enough at the beginning: <code>tmux</code> to start, Ctrl+B and then D to leave, <code>tmux attach</code> to come back. Whoever works regularly on servers does not start anything long without it.</p>
''', kw=['job control', 'background', 'foreground', '&', 'Ctrl+Z', 'jobs', 'fg', 'bg', 'wait', 'nohup', 'disown', 'tmux', 'screen', 'SIGHUP'])

K.lesson('levels', 'Processes from school to research', f'''
<h3>Who is allowed to go first</h3>
<p>When more processes want to calculate than there are cores, the kernel has to share out the time. It gives each a few thousandths of a second, then it is the next one&rsquo;s turn, and so on in a circle, so quickly that it looks to you as if everything were running at the same time.</p>
<p>You can influence how generous it is to somebody. The value is called nice, and that is meant literally. A process with a high nice value is polite and lets others go first. <code>nice -n 15 ./report.sh</code> says: calculate if nobody else needs the time just now. With a lot of work in the background, such as packing up photographs, this means that you do not notice it at all. An ordinary user may make his processes only more polite. To push to the front, you have to be root.</p>
{ladder(
    '<p>Every running program is a process with a number. ps and top show them, kill asks one to stop, and & runs a command in the background so you can keep typing.</p>',
    f'<p>Processes are created by fork() and execve(), reaped by the parent with wait(), and controlled with signals. nice values from -20 (most favoured) to 19 (least) change the share of CPU time: <code>nice -n 10 CMD</code> starts a command politely, <code>renice -n 5 -p PID</code> changes a running one, and only root may lower the value.</p>',
    '<p>Linux schedules threads, not processes: each is a task_struct, and threads are tasks that share memory, made with clone(). Since kernel 6.6 the default scheduler is EEVDF (Earliest Eligible Virtual Deadline First), which replaced CFS and still turns nice values into weights. Process groups and sessions let the terminal driver send Ctrl+C and Ctrl+Z to the whole foreground pipeline. Control groups (cgroups v2) limit CPU, memory and I/O for groups of processes, which is the base of containers and systemd services.</p>',
    '<p>Research on scheduling now targets huge core counts and mixed workloads: sched_ext (merged in Linux 6.12) lets schedulers be written as eBPF programs and loaded at runtime, so new policies can be tested without rebuilding the kernel. Work on memory pressure (PSI, pressure stall information) and on user space OOM killers such as systemd-oomd aims to keep phones and servers responsive under load instead of freezing.</p>')}
{scene('the runaway report', '<p>Users say the server is slow. The engineer runs <code>top</code>, presses P and sees a reporting script at 100% CPU for two hours. <code>pgrep -a report</code> gives PID 7310. <code>kill 7310</code> sends SIGTERM, the script logs "shutting down" and exits after closing its database connection. The fix for tomorrow: run it with <code>nice -n 15</code> so it never slows down the web shop again.</p>')}
<h3>A wrong belief: if a process uses 100 per cent, something is broken</h3>
<p>A hundred per cent means that one core is fully busy. If you are converting a film, that is what you want. You paid for the processor, after all. In top a process may even show 400 per cent, and that means it is using four cores at once. It only becomes a problem if you do not know why. A program that is doing nothing useful and still shows 100 per cent is probably going round in a circle. One that has been calculating for two minutes because you have asked it to is simply working.</p>
<p>And the reverse is a mistake too. A server that is slow and shows only 5 per cent is not healthy. It is waiting for something, for a disk, for a database, for an answer from the network. The processor is often the wrong place to look.</p>
<h3>What you should take with you</h3>
<ul><li>A program is the recipe, a process is the cooking. Every process has a number and a parent.</li><li><code>ps aux</code> is a photo, <code>top</code> a film. Compare the load with the number of cores.</li><li><code>kill</code> sends a signal. First the normal one, wait, and only in an emergency <code>-9</code>.</li><li>Exit status 143 means asked to stop, 137 means forced.</li><li>Ctrl+Z pauses, <code>bg</code> lets it go on at the back, <code>fg</code> brings it to the front.</li><li>For long work on other people&rsquo;s computers: tmux.</li></ul>
<p>Something for today: start <code>sleep 500</code>, stop it with Ctrl+Z, let it go on in the background, find its number with <code>pgrep</code>, look at who its parent is with <code>ps -o pid,ppid,stat,cmd</code>, and end it politely. Then ask the shell with <code>wait</code> and <code>$?</code> what the exit status was, and work out in your head why it is this number.</p>
''', kw=['nice', 'renice', 'niceness', 'scheduler', 'EEVDF', 'CFS', 'task_struct', 'clone', 'threads', 'process group', 'session', 'cgroups', 'sched_ext', 'PSI'])

K.quiz('e', 'What is a PID?', ['A password ID', 'The number that identifies a running process', 'A program file', 'A disk partition'], 1, 'Process ID.', 'Every process gets a unique process ID.')
K.quiz('e', 'Which key combination sends SIGINT to the program in the foreground?', ['Ctrl+Z', 'Ctrl+C', 'Ctrl+D', 'Ctrl+L'], 1, 'C for cancel.', 'Ctrl+C sends SIGINT.')
K.quiz('e', 'Which command runs sleep 100 in the background?', ['sleep 100 bg', 'bg sleep 100', 'sleep 100 &', 'sleep &100'], 2, 'Trailing symbol.', 'A trailing & starts a background job.')
K.quiz('e', 'Which signal does plain kill PID send?', ['SIGKILL (9)', 'SIGTERM (15)', 'SIGHUP (1)', 'SIGSTOP (19)'], 1, 'The polite one.', 'kill defaults to SIGTERM.')
K.quiz('m', 'A job was stopped with Ctrl+Z. Which command lets it continue without taking over the terminal?', ['fg', 'bg', 'jobs', 'nohup'], 1, 'Background.', 'bg continues a stopped job in the background.')
K.quiz('m', 'Why should kill -9 be the last resort?', ['It is slower', 'The program cannot catch it, so it cannot save work or clean up', 'It needs root', 'It restarts the computer'], 1, 'No handler.', 'SIGKILL cannot be caught.')
K.quiz('m', 'A script reports exit status 137. What happened?', ['It ran out of disk', 'It was killed by SIGKILL (128 + 9)', 'It finished normally', 'It got SIGTERM'], 1, '128 plus the signal.', '137 − 128 = 9, SIGKILL.')
K.quiz('m', 'What does ps -ef show that plain ps does not?', ['Only your terminal', 'Every process, with the parent PID', 'Only root processes', 'Disk usage'], 1, 'e for every, f for full.', 'ps -ef lists all processes with PPID.')
K.quiz('m', 'Which command keeps a job running after you log out, writing to nohup.out?', ['nohup ./job.sh &', 'nice ./job.sh', 'jobs ./job.sh', 'fg ./job.sh'], 0, 'No hang up.', 'nohup ignores SIGHUP.')
K.quiz('h', 'What is a zombie process?', ['A process using 100% CPU', 'A finished process whose parent has not read its exit status', 'A virus', 'A stopped process'], 1, 'State Z.', 'It stays in the table until the parent calls wait().')
K.quiz('h', 'Which nice value gives a process the smallest share of a busy CPU?', ['-20', '0', '10', '19'], 3, 'Nicer means more generous.', '19 is the least favoured.')
K.quiz('h', 'Which two signals can never be caught or ignored?', ['SIGINT and SIGTERM', 'SIGKILL and SIGSTOP', 'SIGHUP and SIGCONT', 'SIGQUIT and SIGTSTP'], 1, 'The kernel enforces them.', 'signal(7): SIGKILL and SIGSTOP cannot be caught, blocked or ignored.')
K.quiz('x', 'On a 4 core server, the load average is 8.0. What does it suggest?', ['The server is idle', 'About twice as many tasks want CPU (or disk) as cores can serve', '8 users are logged in', 'Memory is full'], 1, 'Compare with cores.', 'Load counts runnable and uninterruptible tasks.')

K.calc('e', 'A process was killed by SIGTERM (15). What exit status does the shell report?', '143', '128 plus the signal.', ['128 + 15.', 'The shell adds 128 for a signal death.', eq('143')], check=143)
K.calc('e', 'Exit status 130. Which signal number ended the process?', '2', 'Subtract 128.', ['130 − 128 = 2.', 'Signal 2 is SIGINT.', eq('2 (Ctrl+C)')], check=2)
K.calc('m', 'Load average 6.0 on 4 cores. How many tasks, on average, are waiting beyond what the cores can run?', '2', 'Load minus cores.', ['Cores can run 4 at once.', '6 − 4 = 2.', eq('2 waiting')], check=2)
K.calc('m', 'top shows 12.5 us, 2.5 sy, 0.0 ni, 85.0 id. What percent of CPU time is busy?', '15', 'Everything except idle.', ['Busy = us + sy + ni.', '12.5 + 2.5 + 0.0 = 15.', eq('15%')], check=15)
K.calc('m', 'A machine has 8 GiB of RAM. A process shows %MEM 25.0. About how many MiB is that?', '2048', 'A quarter of 8192 MiB.', ['8 GiB = 8192 MiB.', '25% of 8192.', eq('2048 MiB')], check=2048)
K.calc('h', 'Three background jobs: sleep 20, sleep 50, sleep 35, all started together. After how many seconds does wait return?', '50', 'The longest one.', ['wait with no arguments waits for all jobs.', 'They run at the same time.', eq('max(20, 50, 35) = 50 seconds')], check=50)

K.must('Process', 'A running program. PID and parent PPID, created by fork then exec. States R S D T Z. $$ is this shell, $! the last background job.')
K.must('Watch', 'ps for your terminal, ps aux or ps -ef for all, ps -o to pick columns, top live, pgrep -a NAME for PIDs.')
K.must('Signals', 'kill sends SIGTERM (15). kill -9 SIGKILL cannot be caught. Ctrl+C is SIGINT, Ctrl+Z SIGTSTP. Death by signal N gives status 128 + N.')
K.must('Jobs', 'CMD & background, Ctrl+Z stop, jobs list, fg and bg with %N, wait for all. nohup or tmux for work that must survive logout.')
K.must('Priority', 'nice -n 10 CMD starts politely, renice changes a running process. -20 most favoured, 19 least, only root lowers it.')

T = K.topic(
    slug='processes', topic='processes',
    step=(4, 'Processes and the shell environment', 'lx-power-4', 'See and control running programs with ps, top, signals and job control, then shape your shell with variables, PATH, aliases and startup files.', 'Intermediate'),
    title='Processes, jobs and signals', short='Processes and signals', badge='4.1', minutes=50, added='2026-11-23',
    lead='Find out what is running with ps, top and pgrep, stop programs politely or by force with signals, juggle background jobs with &, Ctrl+Z, fg and bg, and keep work alive after logout.',
    desc='What a process is (PID, PPID, fork and exec, states, /proc), ps aux, ps -ef, ps -o, top and load average, pgrep, signals with kill, pkill and killall, exit status 128+N, job control with &, Ctrl+Z, jobs, fg, bg, wait, nohup and disown, nice and renice, and how the Linux scheduler and cgroups work.',
    summary='PIDs and states, ps and top, kill and signals, background jobs, nohup and nice.',
    keywords=['process', 'ps', 'top', 'kill', 'signal', 'SIGTERM', 'SIGKILL', 'jobs', 'fg', 'bg', 'nohup', 'nice', 'pgrep', 'background job'],
    recap='<p>Every running program is a process with a PID. ps and top show them, signals stop or pause them (kill is TERM, -9 is KILL), and job control moves work between foreground and background.</p>')
