# Internals and advanced 1.2: processes inside. fork, execve, exit and wait, copy on write, why builtins exist, the
# process tree and PID 1, exit status and wait status, process states (R, S, D, T, Z, I), zombies and orphans,
# subreapers, threads (clone, LWP, /proc/PID/task), and the scheduler: nice, priorities, scheduling policies (chrt)
# and CPU affinity (taskset).
# Sources: fork(2), clone(2), execve(2), wait(2), waitpid(2), _exit(2), exit(3), credentials(7), proc(5) (stat and
# status), ps(1) (PROCESS STATE CODES), pstree(1), prctl(2) (PR_SET_CHILD_SUBREAPER), sched(7), nice(1), chrt(1),
# taskset(1), pthreads(7), the kernel documentation of the EEVDF scheduler (Linux 6.6), bash(1) (EXIT STATUS).
# Real boxes compile a small C program with gcc and run Python, ps and unshare in the build container. Zombies and
# orphans are shown inside a private PID namespace (unshare --pid --fork --mount-proc), so ps shows only the demo.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('born', 'fork, exec, exit and wait', f'''
<h3>The baker who has a twin</h3>
<p>In a fairy tale a baker is asked to deliver a cake to the other end of the village. He has no time. So he makes a copy of himself. Two bakers are standing in the bakery, with the same apron, the same thoughts, the same flour on their noses. The only thing that distinguishes them: one of them knows &ldquo;I am the original&rdquo;, and the other knows &ldquo;I am the copy&rdquo;. The copy takes off the apron, puts on a messenger&rsquo;s cap, forgets everything about baking and becomes a messenger. The original waits at the window until the messenger comes back and says how it went.</p>
<p>This is not a fairy tale. It is exactly the way in which every program on your computer is started, thousands of times a day. Copying is called fork. Changing into something else is called exec. Reporting back is exit, and waiting at the window is wait.</p>
{steps('The life of one command', [
    '<b>fork()</b>: the kernel makes a child that is a copy of the parent, with a new PID. fork returns twice: 0 in the child and the child’s PID in the parent. On Linux the system call behind it is clone.',
    '<b>execve(path, argv, envp)</b>: the child loads a new program. The PID, the parent, the open file descriptors and the current folder stay. Memory, code and signal handlers are replaced.',
    '<b>exit(status)</b>: the program ends. The kernel frees almost everything but keeps the exit status for the parent.',
    '<b>wait()</b> or waitpid(): the parent collects the status, and only then does the process disappear completely. In bash the status ends up in <code>$?</code>.'])}
<p>At first this seems laborious. Why copy the whole baker if a messenger is wanted? Why is there no command &ldquo;start a messenger&rdquo;?</p>
<p>The secret lies in the moment between the two. The copy is still a baker. It knows everything and is allowed everything. In this moment it can arrange things for the messenger: put a different bag in his hand, open a different door, send him to a different street. Only then does it change. This is how redirection works. When you type <code>ls &gt; list.txt</code>, the shell copies itself, the copy opens <code>list.txt</code> and connects its output to it, and then turns into <code>ls</code>. <code>ls</code> does not know anything about it. It writes to its output, as always.</p>
<p>And the copying is hardly any work at all. How that is possible you will learn in the chapter on memory, which comes after the next one.</p>
{play('lx-fork')}
<p>Five situations are available in the animation. Begin with <code>ls</code>, that is the normal case with all four steps. Then take <code>cd /tmp</code> and look at how much is missing. No copy is made there. If <code>cd</code> were a separate program, a copy would change the folder and then die, and you would still be standing where you were. That is why <code>cd</code> is built into the shell. With the last two something goes wrong, and we come to these in a moment.</p>
{run('fork, exec and wait in a small C program', """cat > forkdemo.c <<'EOF'
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>

int main(void) {
    printf("parent %d starts\\n", getpid());
    fflush(stdout);
    pid_t pid = fork();
    if (pid == 0) {
        printf("child %d, my parent is %d\\n", getpid(), getppid());
        fflush(stdout);
        execlp("ls", "ls", "/nope", (char *)NULL);
        _exit(127);
    }
    int status;
    waitpid(pid, &status, 0);
    printf("child %d exited with status %d\\n", pid, WEXITSTATUS(status));
    return 0;
}
EOF
gcc -Wall -o forkdemo forkdemo.c
./forkdemo""", note='fork returns 0 in the child, which prints its own PID and its parent and then runs execlp, a libc helper for execve that searches PATH. ls fails because /nope does not exist and exits with 2. The line after execlp only runs if exec itself fails (127 is what shells use for “command not found”). The parent waits for exactly this child and reads its status with WEXITSTATUS. fflush matters: without it, text still sitting in the output buffer would be copied by fork and could be printed twice.')}
<p>You do not need to know C to read this. Look at <code>fork()</code>. Before this line there is one program, after it there are two, and both go on running at the same place. One gets a 0 as the answer and knows: I am the copy. The other gets a number, and that is the number of its child.</p>
<p>The child reports its name, 26157, and then turns into <code>ls</code>. The line <code>_exit(127)</code> after it is never reached, because after a successful <code>exec</code> there is nobody left who could read it. The baker is gone. Only if the program does not exist does he remain, and he ends with 127. You know this number: &ldquo;command not found&rdquo;.</p>
<p>At the end the parent reports: child exited with status 2. This is precisely the number that the shell shows you in <code>$?</code>.</p>
{note('This split is why redirections and pipes are easy in Unix. Between fork and exec, the child can close and reopen file descriptors (dup2, as in chapter 1.1), change folder, drop privileges or set limits, and the new program simply starts with that setup.', 'tip')}
''', kw=['fork', 'clone', 'execve', 'exec', 'exit', 'wait', 'waitpid', 'WEXITSTATUS', 'exit status', 'process creation', 'child process', 'parent process', 'copy on write', 'execlp', 'fflush', 'shell builtin'])

K.lesson('tree', 'The process tree, PID 1 and exit statuses', f'''
<h3>Everybody comes from somebody</h3>
<p>If every process is made by another one, then there is a family tree. At the very top stands number 1, which the kernel itself started at switch-on. Everyone else is descended from it.</p>
<h3>What a child inherits</h3>
<p>A child does not come into the world empty-handed. From its parent it receives the folder in which it is standing, the environment with all exported variables, the open files, the user, the limits and the niceness. It is a copy, after all. After that each of them goes its own way. If the child changes a variable, the parent does not notice anything.</p>
<p>This one sentence explains a whole row of things that seemed like isolated rules in earlier chapters. Why a script cannot change the folder of your shell. Why <code>export</code> is needed, and why it only works downwards and never upwards. Why a program that you start with sudo starts others that are root as well. It is always the same thing: inheritance goes from top to bottom, and at the time of the birth.</p>
{cmdtable([
    ('pstree, pstree -p', 'The process tree, with PIDs', 'pstree -p $$'),
    ('ps -o pid,ppid,stat,cmd', 'Choose the columns, here the parent and the state', 'ps -o pid,ppid,stat,cmd'),
    ('ps -ef --forest', 'All processes, children indented under their parents', 'ps -ef --forest'),
    ('echo $?', 'Exit status of the last command', 'false; echo $?'),
    ('echo ${{PIPESTATUS[@]}}', 'Exit statuses of every command in the last pipeline', 'false | true; echo ${{PIPESTATUS[@]}}')])}
<p><code>pstree -p $$</code> shows you your own small branch. And with <code>ps -ef --forest</code> you see the entire tree. Follow it upwards from your shell: shell, terminal or sshd, systemd. That is how you came into the house.</p>
{table(['Status', 'Meaning'], [
    ['0', 'success'],
    ['1 to 125', 'the program’s own error codes (grep: 1 no match, 2 error)'],
    ['126', 'found but could not be run (no x permission)'],
    ['127', 'command not found'],
    ['128 + N', 'killed by signal N: 130 is Ctrl+C (SIGINT, 2), 137 is SIGKILL (9), 143 is SIGTERM (15)']])}
<p>When a process dies, it leaves a small slip with a number for its parent. 0 means everything was fine. That is unusual, since in most things in life a zero is bad. But there is only one way of succeeding and a hundred ways of failing, and so the many numbers are there for the failures.</p>
<p>Learn the last line of the table by heart: 128 plus the number of the signal. 137 is 128 plus 9, it was killed by force, very often by the kernel because the memory was used up. 143 is 128 plus 15, somebody asked it politely to stop. 130 is Ctrl and C. If a container dies during the night with &ldquo;exit code 137&rdquo;, you now know where to look.</p>
{run('A tree, and statuses from signals', """bash -c 'sleep 30 & sleep 30 & pstree -p $$ | sed -E "s/[0-9]+/N/g"; kill %1 %2'
sleep 30 &
kill -TERM $!
wait $!
echo "status $?"
sleep 30 &
kill -KILL $!
wait $!
echo "status $?"
bash -c 'exit 300'
echo "status $?\"""", note='pstree draws the inner bash with its children: the two sleeps and the two sides of the pipe, pstree and sed (which hides the process ids, as they change every run). When its output is not a terminal, pstree draws with plain ASCII characters instead of lines. A process killed by a signal has no exit code of its own, so the shell reports 128 plus the signal number: 143 for SIGTERM and 137 for SIGKILL. A status is only 8 bits, so exit 300 becomes 300 − 256 = 44.')}
<p>The last line contains a surprise. <code>exit 300</code> turns into 44. On the slip there is only room for 8 bits, that is for the numbers from 0 to 255. 300 minus 256 is 44. And 256 itself would turn into 0, that is into &ldquo;everything fine&rdquo;. So never use a number above 125 in your scripts.</p>
{note('PID 1 is special. On Ubuntu it is systemd, which starts every service. The kernel never lets PID 1 die (if it exits, the kernel panics), it does not get signals it has no handler for, and it becomes the parent of every orphaned process. In a container, your own program may be PID 1, which is why containers use a small init such as tini or docker run --init.', 'warn')}
<p>What this note says about containers has given many people a headache. In a container your program is suddenly number 1. It is supposed to look after orphans and does not know anything about it. And number 1 does not react to a polite signal for which it has made no arrangements. So <code>docker stop</code> waits for ten seconds and then kills it. The remedy is a tiny helper as number 1, <code>--init</code>.</p>
''', kw=['process tree', 'pstree', 'PPID', 'PID 1', 'systemd PID 1', 'init', 'ps -ef --forest', 'exit status', '$?', 'PIPESTATUS', '126', '127', '128+N', 'exit code 137', 'exit code 143', 'tini', 'docker run --init'])

K.lesson('states', 'Process states, zombies and orphans', f'''
<h3>Waiting, sleeping, being dead</h3>
<p>In the waiting room of a doctor&rsquo;s practice there are always more people than in the consulting room. With processes it is the same. On your computer several hundred are alive, and at this moment perhaps two are working. All the others are waiting for something: for a key press, for a packet, for a clock.</p>
{table(['STAT', 'State', 'What it means'], [
    ['R', 'running or runnable', 'on a CPU now, or waiting in the run queue for one'],
    ['S', 'interruptible sleep', 'waiting for something: input, a timer, a network packet. Most processes, most of the time'],
    ['D', 'uninterruptible sleep', 'waiting for I/O inside the kernel, usually a disk or a network file system. Cannot be killed until the I/O ends'],
    ['T', 'stopped', 'paused by SIGSTOP or Ctrl+Z, or held by a debugger'],
    ['Z', 'zombie', 'has exited, but the parent has not called wait yet'],
    ['I', 'idle', 'an idle kernel thread'],
    ['extra letters', '<code>s</code> session leader, <code>l</code> has threads, <code>+</code> in the foreground, <code>&lt;</code> high priority, <code>N</code> low priority', '']])}
<p>Two of the letters deserve a special look.</p>
<p>D is the sleep from which nobody can be woken. The process has asked the disk for something and is waiting inside the kernel, at a point at which it cannot be interrupted. Not even <code>kill -9</code> helps. That is not a stubborn process. The signal is lying in its letter box, and it will read it as soon as the disk answers. If you see many D&rsquo;s, then do not look for the fault in the programs but at the disk or the network drive.</p>
<p>Z is a zombie, and it is less frightening than its name. The process is dead. Its memory is free, its files are closed. All that is left is the slip with the number that is waiting to be collected by its parent. Somebody has died, but nobody has fetched the certificate yet. You cannot kill a zombie, since it is already dead. You have to ask the parent why it is not fetching the slip.</p>
<p>A few zombies are entirely normal, by the way. Between the death of a child and the collecting there is always a small moment, and if you look at exactly this moment, you see one. It becomes a problem only if they become more. Each one occupies a number, and the numbers are limited. That is why one does not watch whether there are zombies but whether their number is growing.</p>
{run('Make a zombie and an orphan, in a private PID namespace', """unshare --pid --fork --mount-proc bash -c '
bash -c "sleep 1 & exec sleep 4" &
sleep 2
ps -o pid,ppid,stat,args | cut -c1-44
wait
bash -c "sleep 3 &"
ps -o pid,ppid,stat,args | cut -c1-44
true'""", note='unshare gives the demo its own PID namespace, so the outer bash is PID 1 here and ps sees only the demo. The inner bash starts sleep 1 in the background and then replaces itself with sleep 4 (exec), a program that never calls wait. When sleep 1 exits, it stays behind as a zombie, Z and &lt;defunct&gt;, with its parent still alive. In the second part, bash -c starts sleep 3 and exits at once. The orphaned sleep gets PID 1 as its new parent (PPID 1), and PID 1 will reap it.', root=True)}
<p>In the box both are produced on purpose. First the zombie: number 4, <code>Z</code>, <code>&lt;defunct&gt;</code>. Its parent is number 2, and that has turned into <code>sleep 4</code>. A <code>sleep</code> sleeps. It does not know that it has a child, and never asks after it.</p>
<p>Then the orphan. The parent ends first, the child goes on living. Look at the PPID in the second list: number 8 has the parent 1. Number 1 has adopted it. That is one of its duties, and it does it conscientiously. If an orphan dies, number 1 fetches the slip at once. From this follows the trick for getting rid of a crowd of zombies: end the parent. Then they are all orphans, number 1 adopts them, and in the same instant they are gone.</p>
{note('Many processes in state D at once, a high load average with idle CPUs, and commands that hang on <code>ls</code> often mean a disk or an NFS server that does not answer. kill -9 cannot help with D, because the signal is only handled when the I/O returns. Look at <code>dmesg</code> for I/O errors and at the storage itself.', 'tip')}
''', kw=['process state', 'STAT column', 'R running', 'S sleeping', 'D uninterruptible sleep', 'T stopped', 'Z zombie', 'defunct', 'I idle', 'orphan process', 'reparenting', 'subreaper', 'unshare --pid', 'PID namespace', 'reap', 'SIGCHLD', 'NFS hang'])

K.lesson('threads', 'Threads and the scheduler', f'''
<h3>Several cooks in one kitchen</h3>
<p>A process is a kitchen with a cook. If you want more to happen at the same time, there are two ways. You can build a second kitchen with a second cook. They do not get in each other&rsquo;s way, but if one needs salt from the other, he has to go over and knock. Or you put a second cook into the same kitchen. Everything lies to hand for both of them. But now both of them reach for the same pan, and if one of them sets fire to the kitchen, it burns down for both.</p>
<p>The second kitchen is a second process. The second cook is a thread.</p>
{table(['', 'Process', 'Thread'], [
    ['Memory', 'its own address space', 'shares the address space of its process'],
    ['Made with', 'fork (clone without sharing flags)', 'pthread_create (clone with CLONE_VM, CLONE_FILES and others)'],
    ['Seen as', 'a PID in ps', 'a TID, shown as LWP in ps -L, and a folder in /proc/PID/task/'],
    ['A crash', 'affects only that process', 'takes down the whole process'],
    ['Talking', 'pipes, sockets, shared memory', 'any variable, with locks to stay safe']])}
<p>Browsers show you both. Every web page gets a process of its own, so that a crashing page does not drag the others along with it. Within a page several threads work at the same time.</p>
<p>In Linux the difference is smaller than elsewhere. For the kernel both are simply tasks that it distributes over the processors. They only differ in how much they share with their siblings.</p>
{run('Threads of a Python program, nice and the scheduling policy', """cat > threads.py <<'EOF'
import os, subprocess, threading, time
for i in range(3):
    threading.Thread(target=time.sleep, args=(3,)).start()
subprocess.run(["ps", "-L", "-o", "pid,lwp,nlwp,stat,comm", "-p", str(os.getpid())])
print("tasks:", len(os.listdir(f"/proc/{os.getpid()}/task")))
EOF
python3 threads.py
nice -n 10 sleep 30 &
ps -o pid,ni,pri,comm -p $!
chrt -p $!
kill $!""", note='The Python program has one PID and four threads: the main thread, whose TID equals the PID, and three more. NLWP counts them, l in Sl says the process has threads, and every thread has a folder under /proc/PID/task. nice -n 10 starts sleep with a lower priority: NI 10, and ps shows PRI 9 on its own scale where a higher number means more important. chrt shows the normal policy SCHED_OTHER, the one nearly every program uses.')}
<p>One PID, four times. The column LWP distinguishes them. If a program in <code>top</code> shows 380 per cent, it is not a mistake in the calculation. Four cooks are working at almost full speed. If you press <code>H</code> in <code>top</code>, you see each of them on their own.</p>
<p>Who gets the processor when more want to work than there are places? For that there is the scheduler. It keeps a kind of account for everybody of how much time they have had, and lets whoever has had too little go next. With <code>nice</code> you can influence this. The name is meant literally: whoever is nicer lets others go first. 19 is a saint. Minus 20 is somebody who pushes to the front, and that is why only root may choose a negative number.</p>
<p>Why is &ldquo;a variable that both of them use&rdquo; a danger with threads? Two cooks look into the salt box at the same moment. Both think: there is a pinch missing. Both put one in. Now the soup is too salty, although each of them did everything right. This is called a race condition, and it is one of the most unpleasant faults there are, since it only happens when two do something at precisely the same time. On ninety-nine days everything goes well. The remedy is a lock: whoever is at the box holds the lid shut until they have finished.</p>
<p>Processes do not know this problem to the same degree, since each has its own box. In exchange they have to send each other letters if they want to share something. So the rule of thumb is: take separate processes as long as you can. Take threads when they really have to work on the same thing together.</p>
{table(['Tool', 'What it changes'], [
    ['<code>nice -n N CMD</code>, <code>renice -n N -p PID</code>', 'niceness from -20 (most CPU) to 19 (least). Only root may lower it below 0'],
    ['<code>chrt -f -p 50 PID</code>', 'real-time policy SCHED_FIFO with priority 1 to 99, which always runs before normal tasks (careful: it can freeze a machine)'],
    ['<code>chrt -b CMD</code>, <code>chrt -i CMD</code>', 'SCHED_BATCH for long batch jobs, SCHED_IDLE for work that should only use idle CPU'],
    ['<code>taskset -c 0,1 CMD</code>', 'CPU affinity: which CPUs a process may run on'],
    ['<code>ionice -c 3 CMD</code>', 'disk I/O priority, class 3 is idle'],
    ['<code>systemd-run --scope -p CPUQuota=50% CMD</code>', 'a hard CPU limit through cgroups (chapter 3.1)']])}
<p>For everyday work the first line is enough. If you start something large that is in no hurry, a backup, a conversion of films, then put <code>nice -n 19</code> in front of it. If nobody else wants anything, it runs just as fast as otherwise. If somebody comes, it steps aside.</p>
{note('Since Linux 6.6 the normal scheduler is EEVDF (earliest eligible virtual deadline first), which replaced CFS. Both give each runnable task a fair share of CPU time weighted by its nice value: each nice step changes the weight by about 25 percent, so a nice 0 task gets about 1.25 times the CPU of a nice 1 task when they compete.', 'tip')}
''', kw=['thread', 'pthread', 'clone', 'CLONE_VM', 'TID', 'LWP', 'NLWP', 'ps -L', '/proc/PID/task', 'scheduler', 'EEVDF', 'CFS', 'nice', 'renice', 'niceness', 'PRI', 'chrt', 'SCHED_OTHER', 'SCHED_FIFO', 'SCHED_BATCH', 'SCHED_IDLE', 'real-time priority', 'taskset', 'CPU affinity', 'ionice'])

K.lesson('practice', 'Practice: follow processes through their life', f'''
<h3>Your turn</h3>
<p>You start a process, look at its parent, pause it, wake it up, and end it. After each step look at the letter in the column STAT. Say what you expect before you look.</p>
{lab('Process life cycle', [
    ('Show the process tree.', 'pstree', [{'out': r'systemd─┬─bash'}]),
    ('Show the tree with process ids.', 'pstree -p', [{'out': r'bash\(\d+\)'}]),
    ('Start sleep 300 in the background.', 'sleep 300 &', [{'out': r'^\[1\] \d+'}]),
    ('Show the columns pid, ppid, stat and cmd of your processes.', 'ps -o pid,ppid,stat,cmd', [{'out': r'sleep 300'}]),
    ('Show the State line of the background job in /proc (its PID is in $!).', 'grep State /proc/$!/status', [{'out': r'S \(sleeping\)'}]),
    ('Stop the job with SIGSTOP.', 'kill -STOP %1', [{'cmd': r'kill\s+-(STOP|19|SIGSTOP)'}]),
    ('Read its State again.', 'grep State /proc/$!/status', [{'out': r'T \(stopped\)'}]),
    ('Let it continue.', 'kill -CONT %1', [{'cmd': r'kill\s+-(CONT|18|SIGCONT)'}]),
    ('Run a shell that exits with status 3.', "bash -c 'exit 3'", [{'code': 3}]),
    ('Print the status of the last command.', 'echo $?', [{'out': '^3$'}]),
    ('Start sleep 100 with niceness 10 in the background.', 'nice -n 10 sleep 100 &', [{'cmd': r'nice\s+-n\s*10'}]),
    ('Show pid, ni and cmd of your processes.', 'ps -o pid,ni,cmd', [{'out': r'\s10 sleep 100'}])])}
''', kw=['process lab', 'pstree practice', 'ps -o practice', 'proc status practice', 'nice practice'])

K.lesson('levels', 'Processes from school to research', f'''
<h3>What if everything were one kitchen after all</h3>
<p>Making a new process is cheap, and yet it costs something. In the early days of the internet a web server made a new process for every visitor. With a hundred visitors this was fine. With ten thousand the computer was occupied with nothing but making copies.</p>
<p>So there came servers with threads, and then servers such as nginx, with only a few processes, in which a single cook attends to thousands of pots. He does not stand waiting in front of one. He goes round, and wherever something is boiling he stirs. The kernel tells him which pot is ready, with a system call called <code>epoll</code>. This is the idea behind Node.js, behind Python&rsquo;s asyncio, and behind most of the fast servers of today.</p>
{ladder(
    '<p>A process is a program that is running. Each one has a number, a parent that started it, and a state such as running or sleeping. When it ends, it leaves a result code: 0 means everything went well.</p>',
    '<p>Read the tree with pstree and ps, understand fork, exec, exit and wait, exit statuses including 128+N, process states (D, Z, T), zombies and orphans, threads in ps -L, and priorities with nice, chrt and taskset.</p>',
    '<p>Engineers write services that handle SIGTERM and SIGCHLD correctly, use process supervisors (systemd units with Restart=, or a small init in containers), choose between processes and threads (or event loops) for concurrency, pin latency critical work to CPUs, isolate CPUs with isolcpus or cgroup cpusets, and debug with /proc/PID/stack, gdb and perf.</p>',
    '<p>Research studies schedulers (EEVDF, sched_ext in Linux 6.12, which lets schedulers be written as BPF programs), the cost of fork for large processes and alternatives such as posix_spawn and vfork, process creation in microservices and serverless systems that start thousands of short tasks per second, and lightweight virtual machines such as Firecracker.</p>')}
{scene('the server that ran out of process ids', '<p>A monitoring agent on a build server started a small check script every second, but never called wait for it. After two days, ps showed over 30000 &lt;defunct&gt; entries, and new logins failed with “fork: retry: Resource temporarily unavailable”. Killing the agent made systemd the parent of all zombies, which reaped them in a second. The vendor fixed the agent, and the team added a check that alerts when the number of Z processes grows.</p>')}
<h3>Going into the background for good</h3>
<p>Now you also understand what a daemon is, one of those services that are always there. In former times such a program had to go to a lot of trouble in order to become one. It copied itself, let the parent die, became an orphan, was adopted by number 1, copied itself once more, and closed all its files. All of this only so that it was no longer attached to the terminal of the person who had started it.</p>
<p>Today nobody has to do that any more. systemd starts the program directly as its own child, holds it by the hand, and is informed at once when it dies. That is the deeper reason why in the chapter on services a program is supposed to stay in the foreground. If it still performs the old dance, systemd loses sight of it.</p>
<h3>A second example: the bird box camera</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A biology group at a school in the region of Kaunas has put up a camera in a nesting box. Every ten seconds a script starts a small program that takes a picture and puts it in a folder. After a day and a half it stops. No pictures, and it is not possible to sign in by ssh either: &ldquo;fork: retry: Resource temporarily unavailable.&rdquo;</p>
<p>Domantas, sixteen, pulls the plug and starts again. The pictures come. This time he watches. After an hour he types <code>ps -ef | grep -c defunct</code>. 361. One of them is the <code>grep</code> itself, and the other 360 are the pictures. An hour has 360 times ten seconds. So for every picture one zombie.</p>
<p>He looks into the script, which is written in Python. There it says <code>subprocess.Popen(["snap", name])</code>, and that is all. The script starts a child and turns to other things. It never asks how it went. For every child a slip with a number remains lying there. The small computer allows 32,768 processes, and that is used up after a good three and a half days. The limit for one user was lower, and so it was already over after a day and a half.</p>
<p>He changes one word. <code>subprocess.run</code> instead of <code>Popen</code>. <code>run</code> starts the child and waits for it. The next evening: <code>ps -ef | grep -c defunct</code>, 1, and that is the <code>grep</code> itself.</p>
<p>In April five blue tits hatch. All the pictures are there. And in the report of the group there is a paragraph with the heading &ldquo;The dead who were not collected&rdquo;. The teacher asked twice what it was about.</p>
<h3>A wrong belief: kill -9 is the proper way to end something</h3>
<p>Because it always works, many people get used to typing <code>kill -9</code> straight away. But with it the process gets no chance at all to do anything. It does not close the database, does not delete its temporary files, does not say goodbye to anyone. It is as if somebody were pulled out of the kitchen while the cooker is on. First comes a plain <code>kill</code>, that is 15, a request. Wait for ten seconds. Most of them go of their own accord then, and tidy up beforehand. Only whoever does not listen gets the 9.</p>
<h3>What you should take with you</h3>
<ul><li>Every process is created by a copy, <code>fork</code>, which then turns into something else, <code>exec</code>.</li><li>Between the two the shell arranges redirections. That is why programs do not need to know anything about them.</li><li>Exit status: 0 good, 127 not found, 128 plus N killed by signal N.</li><li>Z is dead and only waiting for its parent. D cannot be woken and is waiting for a disk.</li><li>Orphans are adopted by number 1.</li><li>Processes have a kitchen each. Threads share one.</li></ul>
<p>Something for today: open two terminals. In the first type <code>sleep 500</code>. In the second look for it with <code>ps -ef | grep sleep</code>, read off its parent, and follow it upwards, from PPID to PPID, until you arrive at 1. Write down the names. It is the family tree of a program that does nothing except sleep, and it reaches back to the moment at which you switched the computer on.</p>
''', kw=['process supervisor', 'Restart=', 'posix_spawn', 'vfork', 'sched_ext', 'isolcpus', 'cpuset', '/proc/PID/stack', 'gdb', 'Firecracker', 'Resource temporarily unavailable', 'fork bomb'])

K.quiz('e', 'Which system call makes a copy of the running process?', ['exec', 'fork', 'wait', 'kill'], 1, 'Copy.', 'On Linux it is clone underneath.')
K.quiz('e', 'What does exec do?', ['Makes a new process', 'Replaces the program inside the current process', 'Ends the process', 'Waits for a child'], 1, 'Same PID, new program.', 'Open files stay.')
K.quiz('e', 'What does exit status 0 mean?', ['Error', 'Success', 'Killed', 'Not found'], 1, 'Zero is good.', 'Anything else is an error.')
K.quiz('e', 'Which command draws the process tree?', ['ls -R', 'pstree', 'tree', 'top'], 1, 'Process tree.', 'pstree -p adds PIDs.')
K.quiz('m', 'Why is cd a shell builtin?', ['It is faster', 'A child process could not change the shell’s own folder', 'It needs root', 'It is older'], 1, 'Own state.', 'The same for export and exit.')
K.quiz('m', 'What is a zombie process?', ['A virus', 'A process that exited but whose parent has not called wait yet', 'A process using 100 % CPU', 'A stopped process'], 1, 'Dead but not collected.', 'State Z, defunct.')
K.quiz('m', 'A program exits with status 137. What happened?', ['Not found', 'It was killed by SIGKILL (128 + 9)', 'It succeeded', 'Permission denied'], 1, '128 plus a signal.', 'Often the OOM killer.')
K.quiz('m', 'Who becomes the parent of an orphan?', ['Nobody', 'PID 1, or the nearest subreaper', 'The shell', 'The kernel thread kthreadd'], 1, 'Reparenting.', 'It reaps the orphan when it exits.')
K.quiz('m', 'What does state D mean?', ['Dead', 'Uninterruptible sleep, usually waiting for disk I/O', 'Daemon', 'Debugging'], 1, 'Deep sleep.', 'kill -9 waits until the I/O ends.')
K.quiz('h', 'How do you get rid of zombies?', ['kill -9 the zombie', 'Make the parent call wait, or end the parent so PID 1 reaps them', 'Reboot only', 'rm /proc/PID'], 1, 'They are already dead.', 'Fix or kill the parent.')
K.quiz('h', 'What do threads of one process share?', ['Nothing', 'The address space and open files', 'Only the PID', 'Only the stack'], 1, 'Shared memory.', 'Each has its own stack and TID.')
K.quiz('h', 'What does nice -n 19 do?', ['Gives the most CPU', 'Gives the process the lowest normal priority', 'Makes it real time', 'Pins it to CPU 19'], 1, 'Nicest to others.', 'Range -20 to 19.')
K.quiz('h', 'Why can text be printed twice after fork in a C program?', ['A kernel bug', 'Unflushed text in the stdio buffer is copied into the child', 'printf runs twice', 'The terminal echoes it'], 1, 'Buffers are copied.', 'Call fflush before fork.')
K.quiz('x', 'Why does a container often need a small init such as tini as PID 1?', ['For networking', 'PID 1 must reap orphans and forward signals, which most programs do not do', 'To save memory', 'For logging'], 1, 'PID 1 duties.', 'docker run --init adds one.')

K.calc('e', 'A process is killed with SIGTERM (15). Which status does the shell report?', '143', '128 plus the signal.', ['128 + 15.', 'Shells add 128.', eq('143')], check=143)
K.calc('e', 'bash -c "exit 260". Which status do you see?', '4', 'Statuses are 8 bits.', ['The status is taken modulo 256.', '260 − 256.', eq('4')], check=4)
K.calc('m', 'Ctrl+C sends SIGINT (2). Which status does the shell show?', '130', '128 plus 2.', ['128 + 2.', 'SIGINT is 2.', eq('130')], check=130)
K.calc('m', 'A parent forks 3 children, and each child forks 2 more. How many processes are there in total, the parent included?', '10', 'Count each level.', ['1 parent.', '3 children, 3 × 2 = 6 grandchildren.', eq('1 + 3 + 6 = 10')], check=10)
K.calc('h', 'A loop calls fork() 4 times, and every process (parent and children) keeps looping. How many processes exist at the end?', '16', 'Doubles each time.', ['Each fork doubles the number.', '2 to the power 4.', eq('2 × 2 × 2 × 2 = 16')], check=16)
K.calc('h', 'pid_max is 32768. A buggy agent leaks 1 zombie per second. After how many whole hours are all process ids used, ignoring the ones already in use?', '9', 'Seconds to hours.', ['32768 seconds.', '÷ 3600 = 9.1.', eq('9 hours')], check=9)
K.calc('x', 'Each nice step changes the CPU weight by about 1.25 times. Roughly how many times more CPU does a nice 0 task get than a nice 3 task?', '2', 'Multiply three times.', ['1.25 × 1.25 × 1.25 = 1.95.', 'Round.', eq('about 2 times')], check=2)

K.must('Birth and death', 'fork copies (returns 0 in the child), execve replaces the program (PID and open files stay), exit leaves a status, wait collects it. Builtins such as cd run without fork.')
K.must('Tree and status', 'pstree -p, ps -o pid,ppid,stat,cmd. PID 1 is systemd. Status 0 ok, 126 not executable, 127 not found, 128+N killed by signal N (130, 137, 143).')
K.must('States', 'R running, S sleeping, D waiting for I/O (cannot be killed), T stopped, Z zombie. Orphans get PID 1 as parent.')
K.must('Threads', 'Share memory and files. TID shown as LWP in ps -L, folders in /proc/PID/task, l in STAT.')
K.must('Scheduler', 'EEVDF since 6.6. nice and renice -20 to 19, chrt for policies (SCHED_OTHER, FIFO, BATCH, IDLE), taskset for CPUs, ionice for disks.')

T = K.topic(
    slug='process-lifecycle', topic='process-lifecycle',
    step=(1, 'Kernel and processes', 'lx-adv-1', 'Look under the shell: how programs ask the kernel for everything with system calls, how the kernel shows its state in /proc and /sys, and how processes are born, run and die.', 'Expert'),
    title='How processes live: fork, exec, wait, states and threads', short='Process life cycle', badge='1.2', minutes=55, added='2026-11-24',
    lead='Follow a process from fork and exec to exit and wait, read exit statuses and process states, understand zombies and orphans, and see how threads and the scheduler share the CPUs.',
    desc='fork, execve, exit and wait in C and in bash, builtins, the process tree and PID 1, exit statuses and 128+N, process states R, S, D, T, Z, zombies and orphans in a PID namespace, threads with ps -L and /proc/PID/task, and the scheduler with nice, chrt, taskset and EEVDF.',
    summary='fork and exec, wait and exit statuses, states, zombies, orphans, threads, nice.',
    keywords=['fork', 'exec', 'execve', 'wait', 'exit status', 'process tree', 'pstree', 'PID 1', 'process state', 'zombie', 'orphan', 'thread', 'LWP', 'scheduler', 'nice', 'chrt', 'taskset'],
    recap='<p>A process is born when its parent forks and usually runs a new program with execve. It ends with exit, and stays a zombie until the parent collects the status with wait. Orphans move to PID 1. Statuses follow fixed rules (127 not found, 128+N for signals). Threads share their process’s memory, and the EEVDF scheduler shares the CPUs by nice value and policy.</p>')
