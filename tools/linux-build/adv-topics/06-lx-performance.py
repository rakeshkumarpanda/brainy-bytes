# Internals and advanced 3.2: performance analysis. Latency, throughput and utilization, the USE method, the
# 60 second checklist, load average and run queue, vmstat, mpstat, pidstat, top, iostat -x and what %util means on
# SSDs, sar and the sysstat history, time, strace -c and the cost of system calls, perf (stat, top, record,
# report), flame graphs and the eBPF tools of bcc and bpftrace.
# Sources: proc(5) (/proc/loadavg), vmstat(8), mpstat(1), pidstat(1), iostat(1), sar(1), sadc(8), the sysstat
# package files of Ubuntu 24.04 (/etc/default/sysstat, sysstat-collect.timer), top(1), time(1) and the bash manual
# (the time keyword), strace(1), perf-stat(1), perf-top(1), perf-record(1), stress-ng(1), and Brendan Gregg's
# USE method and "Linux Performance Analysis in 60,000 Milliseconds" (Netflix Technology Blog).
# Real boxes run in the build container: stress-ng CPU and disk workers watched with vmstat and pidstat, and dd with
# strace -c to count system calls. The container has 4 CPUs, which the CPU box states. perf is not installed in the
# build container (it needs linux-tools for the running kernel), so perf appears as a command table only.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('method', 'Measure first: the USE method and the 60 second checklist', f'''
<h3>&ldquo;It&rsquo;s slow&rdquo;</h3>
<p>Somebody comes into a garage and says: &ldquo;My car is slow.&rdquo; A poor mechanic begins to exchange things. New tyres. New oil. A different exhaust. After three weeks and a large bill the car is still slow. A good one asks: &ldquo;Slow when? Going uphill, or always? Since when? How long do you need to the motorway now, and how long did you need before?&rdquo; Then they lift the car and discover that the handbrake is slightly on.</p>
<p>&ldquo;The server is slow&rdquo; is exactly such a sentence. Turning screws straight away is tempting, since it feels like working. But without a measurement you do not know where to look, and afterwards you do not know whether it has got better.</p>
<p>So first of all make a number out of the feeling. How long does one request take? How many per second are there? And with the first one be careful with the average. If ninety-nine visitors wait for a tenth of a second and one waits for ten seconds, the average is 0.2, and everything seems wonderful. The one has already gone. For this reason one says &ldquo;99 per cent are faster than ...&rdquo;, in short p99. That shows you what the unlucky ones experience.</p>
{table(['Resource', 'Utilization', 'Saturation', 'Errors'], [
    ['CPU', '<code>mpstat -P ALL 1</code>, us + sy per CPU', '<code>vmstat 1</code> r above the number of CPUs, load average', '<code>dmesg</code> machine check messages'],
    ['Memory', '<code>free -m</code>, available', '<code>vmstat 1</code> si and so (swapping), PSI in /proc/pressure/memory', 'OOM killer lines in <code>journalctl -k</code>'],
    ['Disk', '<code>iostat -xz 1</code> %util', 'aqu-sz, r_await and w_await', '<code>dmesg</code> I/O errors, <code>smartctl -H</code>'],
    ['Network', '<code>sar -n DEV 1</code> rxkB/s and txkB/s against link speed', '<code>nstat</code> or <code>ss -ti</code> retransmits', '<code>ip -s link</code> errors and drops']])}
<p>Then you go round in a circle, and there is a proven order for it, the USE method. There are only four things that can be short: processor, memory, disk, network. For each one you ask three questions. Utilization: how busy is it? Saturation: is somebody queueing in front of it? Errors: is something broken?</p>
<p>Think of a supermarket till. Busy at 80 per cent is not a problem, on the contrary. A queue of fifteen people is one. And if the scanner has to read every article three times, then an additional till does not help either. So three quite different questions, and the second one is the most important. People do not suffer from a till being busy. They suffer from having to queue.</p>
{play('lx-use')}
<p>In the animation you choose a complaint, and one resource after another is checked. Watch how three of four are quickly ticked off. This ticking off is worth just as much as the hit. In five minutes you know where you do not need to look any more.</p>
{cmdtable([
    ('uptime', 'Load averages over 1, 5 and 15 minutes: rising or falling', 'uptime'),
    ('dmesg | tail', 'Recent kernel messages: OOM kills, I/O errors, dropped packets', 'sudo dmesg -T | tail'),
    ('vmstat 1', 'Run queue, memory, swap, I/O and CPU split every second', 'vmstat 1 5'),
    ('mpstat -P ALL 1', 'CPU use per CPU: one hot CPU means a single threaded hot spot', 'mpstat -P ALL 1 3'),
    ('pidstat 1', 'CPU use per process, like a top that scrolls', 'pidstat 1 5'),
    ('iostat -xz 1', 'Per disk: requests, throughput, wait times, queue and %util', 'iostat -xz 1 3'),
    ('free -m', 'Memory in MiB, look at available', 'free -m'),
    ('sar -n DEV 1', 'Network throughput per interface', 'sar -n DEV 1 3'),
    ('sar -n TCP,ETCP 1', 'New TCP connections and retransmits per second', 'sar -n TCP,ETCP 1 3'),
    ('top', 'A summary to check that nothing was missed', 'top')])}
<p>Ten commands, sixty seconds. Write them on a note and stick it to the screen. The point is not that each one is so clever. The point is that at three in the morning, with the telephone ringing, you do not have to think about where to begin.</p>
{note('This list of ten commands is Brendan Gregg’s 60 second checklist from Netflix. All of them come with Ubuntu or with the sysstat package (<code>sudo apt install sysstat</code>), so they are ready before an incident starts.', 'tip')}
''', kw=['performance', 'latency', 'throughput', 'utilization', 'saturation', 'errors', 'USE method', 'Brendan Gregg', '60 second checklist', 'percentile', 'p99', 'bottleneck', 'sysstat', 'PSI', '/proc/pressure'])

K.lesson('cpu', 'CPU: load average, vmstat, mpstat and pidstat', f'''
<h3>The tills</h3>
<p>First the processor. The number that everybody knows is the load. It is the average number of those who are being served right now or are standing in the queue. A load of 4 on a computer with 4 processors: all the tills are open, nobody is waiting. The same 4 on a computer with 1 processor: one is being served and three are waiting. So the load by itself says nothing. Always look at <code>nproc</code> with it.</p>
<p>The three numbers behind it are for one, five and fifteen minutes. Read them like a weather forecast. 12, 6, 2: it is just getting worse. 2, 6, 12: the storm is over.</p>
{run('Two CPU hogs seen by vmstat and pidstat', """nproc
stress-ng --cpu 2 --timeout 6s --quiet &
sleep 1
vmstat 1 3 | awk '{print $1, $2, $13, $14, $15, $16}'
pidstat -u -C stress-ng 1 1 | grep Average
wait""", note='stress-ng starts two workers that only compute. The build machine has 4 CPUs, so two busy workers make us (user time) about 50 %. The first vmstat line is the average since boot, as vmstat(8) says, so it looks quiet. r counts the tasks that run or wait to run. pidstat names the two workers, each near 100 % of one CPU. awk keeps only the columns r, b, us, sy, id and wa.', root=True)}
<p>Two busy workers on four processors. In the column <code>us</code> there are 50 per cent, half of the tills are occupied. <code>r</code> is 2, and with four tills nobody is waiting. And <code>pidstat</code> gives the names: two processes with around 99 per cent each.</p>
<p>Remember the first line of <code>vmstat</code>. It shows something different from the others, <code>us</code> 3. That is the average since the computer was switched on. Always ignore it. Many a person has looked at just this one line and reported that everything was fine.</p>
<p>One more term from this list causes puzzlement again and again, the context switch, <code>cs</code>. If a processor changes from one task to another, it has to put the old papers aside and lay out the new ones. That costs little, but if it happens a hundred thousand times per second, it does nothing but tidy up. A sudden jump in this column often means that far too many threads are fighting over the same lock. Ten people want to go through one door, and each has to be asked to step back again.</p>
{table(['vmstat column', 'Meaning', 'Look out for'], [
    ['r', 'tasks running or waiting for a CPU', 'r above the number of CPUs for a long time: CPU saturation'],
    ['b', 'tasks blocked, waiting for I/O', 'often above 0: a disk problem'],
    ['si, so', 'memory swapped in and out per second', 'both above 0 all the time: not enough RAM'],
    ['bi, bo', 'blocks read from and written to disks per second', 'compare with what the disk can do'],
    ['in, cs', 'interrupts and context switches per second', 'a sudden jump: lock contention or too many threads'],
    ['us, sy', 'CPU time in programs and in the kernel', 'high sy: many system calls, see the next lessons'],
    ['id, wa', 'idle, and idle while waiting for I/O', 'high wa: CPUs are free but tasks wait for the disk'],
    ['st', 'time stolen by the hypervisor for other VMs', 'above a few percent on a cloud VM: noisy neighbours or a too small instance']])}
<p>Two columns in this table are especially informative. If <code>sy</code> is high, the time is not being spent in your program but at the counter, in system calls. And <code>st</code>, stolen time, only exists in the cloud. Your virtual computer would like to calculate, but the real one is just serving somebody else. If there are ten per cent, you are searching for the fault in the wrong house.</p>
{cmdtable([
    ('uptime', 'Load averages for 1, 5 and 15 minutes', 'uptime'),
    ('cat /proc/loadavg', 'The same numbers, plus running/total tasks and the last PID', 'cat /proc/loadavg'),
    ('vmstat DELAY COUNT', 'A line every DELAY seconds, COUNT times, the first is since boot', 'vmstat 1 5'),
    ('vmstat -S M', 'Memory columns in MiB', 'vmstat -S M 1 3'),
    ('mpstat -P ALL 1', 'Per CPU use, find one CPU at 100 %', 'mpstat -P ALL 1 3'),
    ('pidstat 1', 'Per process CPU use (-r memory, -d disk, -w context switches)', 'pidstat -d 1 3'),
    ('ps -eo pid,comm,%cpu --sort=-%cpu', 'Processes sorted by CPU use', 'ps -eo pid,comm,%cpu --sort=-%cpu | head')])}
<p>A classic: the processor is at 25 per cent, and still everything is slow. On a computer with four processors 25 per cent means perhaps that one is running at full speed and three are asleep. The program cannot share out its work. More processors would not help it at all. <code>mpstat -P ALL</code> shows you this, one line per till.</p>
{note('A load of 8 on a 2 CPU machine with id near 0 means CPU saturation. A load of 8 with id high and wa high means tasks in state D, waiting for disk or a hung NFS server, so adding CPUs would not help.', 'warn')}
''', kw=['load average', '/proc/loadavg', 'uptime', 'run queue', 'uninterruptible sleep', 'D state', 'vmstat', 'r column', 'b column', 'si so', 'context switches', 'user time', 'system time', 'iowait', 'steal time', 'mpstat', 'pidstat', 'stress-ng', 'ps --sort', 'nproc'])

K.lesson('disk', 'Disks: iostat, await, queue size and %util', f'''
<h3>The lorry at the ramp</h3>
<p>The disk is by far the slowest part of the computer. If the processor needed one second for a calculation, then a good SSD would need a day or more for a single answer, and an old disk with spinning platters about a year. So it is no wonder that everybody is so often waiting for it.</p>
<p>One recognises it by a strange picture: the processor has nothing to do, and still everything is at a standstill. In <code>vmstat</code> the column <code>wa</code> goes up, waiting, and <code>b</code>, blocked. In <code>ps</code> you see processes in state D.</p>
{run('A disk writer seen by vmstat and pidstat', """mkdir -p /srv/iolab
stress-ng --hdd 1 --hdd-bytes 64M --timeout 5s --quiet --temp-path /srv/iolab &
sleep 1
vmstat 1 3 | awk '{print $1, $2, $9, $10, $15, $16}'
pidstat -d -C stress-ng 1 1 | grep Average
wait
rm -rf /srv/iolab""", note='The hdd worker writes and rereads a 64 MiB file as fast as it can. vmstat shows bo (blocks written per second) jump, and wa rises while id falls. On a slower disk b also shows the tasks blocked waiting for I/O. pidstat -d names the process and its write rate in kB/s. The exact numbers differ on every run and every disk.', root=True)}
<p><code>bo</code>, blocks out, jumps to more than a million per second, that is 1.3 gigabytes. <code>wa</code> rises to 12. And <code>pidstat -d</code> tells you who it is. This last step is the one that people forget. Knowing that the disk is busy does not help yet. Who is keeping it busy is the question.</p>
{table(['iostat -x column', 'Meaning'], [
    ['r/s, w/s', 'read and write requests completed per second (IOPS)'],
    ['rkB/s, wkB/s', 'kilobytes read and written per second (throughput)'],
    ['r_await, w_await', 'average milliseconds per request, including the queue time'],
    ['rareq-sz, wareq-sz', 'average request size in kB: small means random I/O'],
    ['aqu-sz', 'average number of requests in the queue and in service'],
    ['%util', 'share of time the device was busy with at least one request']])}
<p>Two columns are enough at first. await says how many milliseconds one request takes, including the queueing. For an SSD that should be below 1 or 2, for a spinning disk below 20. And aqu-sz is the length of the queue. If both rise, the ramp is overloaded.</p>
<p>The request size is worth a glance as well. A lorry that carries a single brick each time is busy all day long and has hardly moved anything. Many tiny requests are the most frequent reason for a disk that is &ldquo;at 100 per cent&rdquo; with laughable throughput.</p>
{note('On devices that serve many requests in parallel, such as RAID arrays and NVMe or SATA SSDs, %util at 100 does not mean the device is at its limit, as iostat(1) itself warns. Watch await and aqu-sz instead: if the wait times grow while throughput stays flat, the device is saturated.', 'warn')}
<p>What this note says goes against intuition. <code>%util</code> at 100 only means: at least one request was always under way. An old disk could only do one thing at a time, and then 100 was really the limit. An SSD can do dozens at the same time. A motorway on which there is always at least one car is a long way from being full.</p>
{sample('iostat on the practice server', """iostat -xz 1 2""", out="""Linux 6.8.0-practice (brainy) \t11/24/26 \t_x86_64_\t(2 CPU)

avg-cpu:  %user   %nice %system %iowait  %steal   %idle
           2.10    0.00    0.80    0.30    0.00   96.80

Device            r/s     rkB/s   rrqm/s  %rrqm r_await rareq-sz     w/s     wkB/s   wrqm/s  %wrqm w_await wareq-sz     d/s     dkB/s   drqm/s  %drqm d_await dareq-sz     f/s f_await  aqu-sz  %util
sda              3.10     24.50     0.04   1.27    0.61     7.90    5.42     68.20     2.31  29.88    1.92    12.58    0.00      0.00     0.00   0.00    0.00     0.00    0.21    0.85    0.01   0.62

avg-cpu:  %user   %nice %system %iowait  %steal   %idle
           0.84    0.00    0.32    0.12    0.00   98.72

Device            r/s     rkB/s   rrqm/s  %rrqm r_await rareq-sz     w/s     wkB/s   wrqm/s  %wrqm w_await wareq-sz     d/s     dkB/s   drqm/s  %drqm d_await dareq-sz     f/s f_await  aqu-sz  %util
sda              1.24      9.80     0.04   1.27    0.61     7.90    2.17     27.28     2.31  29.88    1.92    12.58    0.00      0.00     0.00   0.00    0.00     0.00    0.21    0.85    0.01   0.25""", note='On the practice server the disk sda is quiet: a few requests per second, 1 to 2 ms per request and under 1 % util. The first report is the average since boot, the second covers the last second. -z hides devices with no activity, which keeps the output short on machines with many loop devices.')}
<p>This is what a quiet disk looks like. Memorise the picture on a good day, on your own computer. On a bad day you will be glad to know what normal looks like.</p>
''', kw=['iostat', 'iostat -x', 'IOPS', 'r_await', 'w_await', 'aqu-sz', '%util', 'rareq-sz', 'disk saturation', 'iowait', 'pidstat -d', 'iotop', 'SSD util', 'NVMe', 'random I/O', 'sequential I/O'])

K.lesson('calls', 'Where the time goes: time, strace -c, perf and eBPF', f'''
<h3>One brick at a time</h3>
<p>Now you know the resource and you know the process. The question remains: what is it doing all this time? There are only three possibilities. It is calculating by itself. It is standing at the counter. Or it is waiting. The simplest command of all tells you which, <code>time</code>: <code>user</code> is calculating, <code>sys</code> is the counter, and if <code>real</code> is much larger than both together, it was waiting.</p>
<p>You will meet the same pattern in many disguises. A program that asks the database once for each of 500 customers instead of once for all 500. A script that starts <code>grep</code> anew for every line of a file. A web page that saves after every key press. In each case the single step is quick, and nobody has anything to reproach themselves with. It is the number that hurts. So whenever something is slow, first ask &ldquo;how many times&rdquo;, and only then &ldquo;how long&rdquo;.</p>
{run('About 200 kB copied with 1 byte and with 64 KiB per call', """dd if=/dev/zero of=/dev/null bs=1 count=200000 2>&1 | tail -n 1
dd if=/dev/zero of=/dev/null bs=64k count=4 2>&1 | tail -n 1
strace -c -o /tmp/one.txt dd if=/dev/zero of=/dev/null bs=1 count=200000 status=none
head -n 4 /tmp/one.txt
strace -c -o /tmp/big.txt dd if=/dev/zero of=/dev/null bs=64k count=4 status=none
head -n 4 /tmp/big.txt""", note='The first copies 200 kB and the second 256 KiB, nearly the same amount. With bs=1 dd makes 200 000 read and 200 000 write calls, and each call crosses into the kernel and back. The rate line shows how much slower that is. strace -c counts the calls: about 200 000 reads and writes against a handful with 64 KiB blocks. strace itself makes every call much slower, so its times are only good for comparing, and it is not for busy production servers.')}
<p>Almost the same amount is copied twice. Once letter by letter, 200,000 trips there and 200,000 back. Once in pieces of 64 KiB, 4 trips. 0.047 seconds against 0.00004. That is more than a thousand times as long, for the same result, on the same computer. No faster processor in the world would make up for this.</p>
<p>This is the most satisfying part of the work. You do not buy anything. You carry a wheelbarrow instead of a single brick.</p>
{cmdtable([
    ('time CMD', 'real (wall clock), user and sys time of one command', 'time gzip -k big.log'),
    ('strace -c CMD', 'Count and time the system calls of a command', 'strace -c -f ./build.sh'),
    ('strace -p PID -T', 'Watch a running process, with the time each call took', 'sudo strace -p 2261 -T -e trace=read,write'),
    ('perf stat CMD', 'CPU counters: cycles, instructions, cache misses, context switches', 'sudo perf stat gzip -k big.log'),
    ('perf top', 'The functions using the most CPU right now, system wide', 'sudo perf top'),
    ('perf record -F 99 -g -p PID', 'Sample stacks 99 times a second for later analysis', 'sudo perf record -F 99 -g -p 2261 -- sleep 30'),
    ('perf report', 'Browse the samples saved in perf.data', 'sudo perf report'),
    ('execsnoop-bpfcc', 'eBPF: print every new process as it starts', 'sudo execsnoop-bpfcc'),
    ('biolatency-bpfcc', 'eBPF: a histogram of disk I/O latency', 'sudo biolatency-bpfcc 10 1'),
    ('runqlat-bpfcc', 'eBPF: how long tasks wait in the CPU run queue', 'sudo runqlat-bpfcc 10 1')])}
<p>Going down through this list, the tools become more powerful. <code>strace -c</code> counts trips but slows down considerably. <code>perf</code> works quite differently. Ninety-nine times a second it takes a look: what are you doing right now? After thirty seconds it has 3,000 snapshots. If the same function is in 2,100 of them, then 70 per cent of the time goes there. That is like a foreman who walks through the hall now and then and notes who is standing where. He does not have to follow anybody around, and nobody becomes slower because of it.</p>
{steps('Profile a slow program with perf', [
    'Install perf on Ubuntu with <code>sudo apt install linux-tools-common linux-tools-$(uname -r)</code>, because perf must match the running kernel.',
    'Record the slow program under real load: <code>sudo perf record -F 99 -g -p PID -- sleep 30</code>.',
    'Look at the hottest functions with <code>sudo perf report</code>, or draw a <b>flame graph</b>: <code>perf script</code> piped into stackcollapse-perf.pl and flamegraph.pl from Brendan Gregg’s FlameGraph project. The widest boxes are where the CPU time goes.',
    'For questions perf cannot answer cheaply, such as the latency of each disk request or how long tasks wait for a CPU, use the eBPF tools of bcc (package bpfcc-tools, commands ending in -bpfcc) or a one line bpftrace program.'])}
<p>The flame graph mentioned in the third step makes a picture out of these snapshots. Each function is a bar, and the width says how much time is spent in it. You look for the widest one. Often it is something quite unexpected. Not the complicated calculation, about which everybody had been racking their brains, but the formatting of a date that is called half a million times.</p>
{note('Unlike strace, perf and eBPF tools sample or count inside the kernel with little overhead, which is why they are the tools for production. Normal users may be limited by kernel.perf_event_paranoid, so run them with sudo.', 'tip')}
''', kw=['time command', 'real user sys', 'strace -c', 'system call overhead', 'dd block size', 'perf', 'perf stat', 'perf top', 'perf record', 'perf report', 'flame graph', 'FlameGraph', 'eBPF', 'bcc', 'bpfcc-tools', 'bpftrace', 'execsnoop', 'biolatency', 'runqlat', 'linux-tools', 'perf_event_paranoid'])

K.lesson('history', 'History with sar, and fixing what you found', f'''
<h3>What was it like last Tuesday</h3>
<p>At nine in the morning somebody says: &ldquo;Tonight at three it was terribly slow.&rdquo; You sit down in front of the computer, and everything is fine. All the tools up to now show the present. For the past somebody must have written it down beforehand.</p>
{steps('Keep a performance history with sysstat', [
    'Install and switch it on: <code>sudo apt install sysstat</code>, set <code>ENABLED="true"</code> in /etc/default/sysstat (it is "false" after install), then <code>sudo systemctl enable --now sysstat</code>.',
    'Read today: <code>sar -u</code> (CPU), <code>sar -r</code> (memory), <code>sar -q</code> (run queue and load), <code>sar -d</code> (disks), <code>sar -n DEV</code> (network).',
    'Read an earlier day with <code>sar -u -f /var/log/sysstat/sa23</code> for the 23rd, and a time window with <code>-s 02:50:00 -e 03:20:00</code>.',
    'For many servers, ship the same numbers to a monitoring system such as Prometheus with node_exporter, and graph them in Grafana.'])}
<p>This takes five minutes and costs practically nothing. Do it on every computer on the day on which you set it up. You will not need it for months. And then there comes a morning on which you type <code>sar -u -s 02:50:00 -e 03:20:00</code> and see how the disk was at its limit from 3.02 to 3.17. Then you look into the crontab, and there it stands at 3.02.</p>
<p>And there is a second benefit. You can compare. &ldquo;38 per cent&rdquo; says nothing. &ldquo;38 per cent, and last month at this time it was 12&rdquo; says a great deal.</p>
{table(['What you found', 'Typical fixes'], [
    ['one process uses all of one CPU', 'profile it with perf, fix the hot loop, or run more workers on the other CPUs'],
    ['every CPU busy, run queue long', 'fewer jobs at once, nice or CPUQuota= for batch jobs, more CPUs'],
    ['swapping (si, so) and OOM kills', 'find the leak, MemoryMax= per service, more RAM'],
    ['disk await high, small requests', 'bigger writes, fewer fsync calls, the page cache, a faster disk'],
    ['many system calls, high sy', 'bigger buffers, batching, fewer small reads and writes'],
    ['high st on a cloud VM', 'a bigger or dedicated instance type']])}
<p>Now you have found it, and the repair begins. Look at how different the remedies are. Someone who has not measured buys more memory for a program that carries single bricks. And with every repair the same rule applies: one thing at a time, and afterwards measure again with the same tool. If you change three things at the same time and it gets better, you do not know which one it was. Perhaps two of them made it worse.</p>
{note('Change one thing at a time and measure again with the same tool. A fix that is not measured is a guess, and a tuning value copied from the internet without a measurement often makes things worse.', 'warn')}
''', kw=['sar', 'sysstat', 'sadc', '/var/log/sysstat', 'sysstat-collect.timer', 'ENABLED true', 'sar -u', 'sar -r', 'sar -q', 'sar -d', 'sar -n DEV', 'sar -f', 'Prometheus', 'node_exporter', 'Grafana', 'tuning', 'CPUQuota', 'MemoryMax', 'measure again'])

K.lesson('practice', 'Practice: find the busy process', f'''
<h3>Your turn</h3>
<p>You produce a process that uses up the processor, and then behave as though you did not know which one it is. Find it by its trail: first the load, then the resource, then the name. Then end it, and measure once more.</p>
{lab('Performance tools', [
    ('Count the CPUs of the server.', 'nproc', [{'out': r'^2$'}]),
    ('Show the load averages with uptime.', 'uptime', [{'out': 'load average'}]),
    ('Read the same numbers from /proc/loadavg.', 'cat /proc/loadavg', [{'out': r'^\d+\.\d\d \d+\.\d\d \d+\.\d\d \d+/\d+ \d+$'}]),
    ('Start a CPU hog in the background: yes with its output sent to /dev/null.', 'yes > /dev/null &', [{'cmd': r'^yes\s*>\s*/dev/null\s*&$'}]),
    ('Run vmstat every second, 3 times.', 'vmstat 1 3', [{'out': r'r\s+b\s+swpd'}]),
    ('Show the use of each CPU with mpstat, once a second, once.', 'mpstat -P ALL 1 1', [{'out': r'Average:\s+0\s+99\.70'}]),
    ('Show CPU use per process with pidstat for one second.', 'pidstat 1 1', [{'out': r'99\.70\s+\d\s+yes'}]),
    ('List processes sorted by CPU use, with pid, comm and %cpu.', 'ps -eo pid,comm,%cpu --sort=-%cpu', [{'out': r'PID COMMAND\s+%CPU\n\s+\d+ yes'}]),
    ('Stop the hog with pkill.', 'pkill yes', [{'cmd': r'^pkill\s+(-x\s+)?yes$'}]),
    ('Show the disks with iostat -xz.', 'iostat -xz', [{'out': r'sda\s+\d'}]),
    ('Show memory in MiB with vmstat -S M.', 'vmstat -S M', [{'out': r'swpd\s+free'}])])}
''', kw=['performance lab', 'find busy process', 'vmstat practice', 'mpstat practice', 'pidstat practice', 'iostat practice'])

K.lesson('levels', 'Performance from school to research', f'''
<h3>A little more load, a great deal more waiting</h3>
<p>There is a law about queues that everybody should have seen once. At a till at which on average one customer comes per minute and is served in half a minute, hardly anybody waits. The till is 50 per cent busy. Now more people come, 80 per cent. The waiting becomes noticeable. At 90 per cent it is twice as long as at 80, and at 95 twice as long again. For the simplest kind of queue the time spent there is the pure serving time divided by the share that is still free.</p>
<p>At 50 per cent: divided by 0.5, that is twice as long. At 90 per cent: divided by 0.1, ten times as long. At 99 per cent: a hundred times.</p>
<p>From this follows why a server that was running wonderfully yesterday is suddenly on its knees today, although only five per cent more visitors have come. It was not five per cent slower. It was standing just before the bend of the curve. So plan with room to spare. A resource that is constantly at 90 per cent is not used well. It is about to tip over.</p>
{ladder(
    '<p>A computer has parts that can get too busy: the processor, the memory, the disk and the network. When one of them has more work than it can do, things wait in a line and the computer feels slow. Good tools show which part is busy.</p>',
    '<p>Use the USE method and the 60 second checklist, read load average, vmstat, mpstat, pidstat, iostat -x and sar, know what %util means on SSDs, compare real, user and sys time, count system calls with strace -c on a test system, and change one thing at a time.</p>',
    '<p>Site reliability engineers set latency objectives in percentiles, profile production with perf and continuous profilers (Parca, Pyroscope), draw flame graphs and off-CPU graphs, trace with eBPF (bcc, bpftrace), size systems with queueing theory and load tests, and tune CPU frequency, NUMA placement, interrupts and I/O schedulers with measurements.</p>',
    '<p>Research works on tail latency at scale, scheduler designs (the EEVDF scheduler since Linux 6.6, sched_ext with BPF schedulers), low overhead always on tracing, performance models of cloud machines with noisy neighbours, and automatic tuning with machine learning.</p>')}
{scene('the slow website at 9 a.m.', '<p>Every morning at 9 the shop’s pages took 6 seconds. The CPUs were at 40 %, so the team first blamed the database. Following the USE method, vmstat showed wa at 35 % and b at 6, and iostat showed w_await of 200 ms on the data disk with small 4 kB writes. pidstat -d named a log shipper that started at 9, read every log file again and called fsync after each line. Batching the writes and moving the logs to their own disk brought the pages back under 300 ms, and sar the next morning showed the disk queue gone.</p>')}
<h3>And the network</h3>
<p>The fourth resource had no lesson of its own, so here it is in brief. If a page is slow, it need not be the server at all. <code>ping</code> shows how long a letter takes there and back. Between Europe and Australia it is about a quarter of a second, and no tuning changes this, since it is close to the speed of light in the cable. If a page fetches forty things one after another, that adds up to ten seconds, although no computer on the way had anything to do. The remedy is then not a faster server but fewer trips, or a copy nearer to the reader.</p>
<p>The second thing is lost packets. TCP sends them again, and nobody gets to see an error. It is only that everything becomes sluggish. <code>nstat -az TcpRetransSegs</code> counts them. If this number is rising while you watch, look for a bad cable, for bad radio reception, or for a line that is too full.</p>
<h3>A second example: the library catalogue on rainy days</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a town library near Tampere there is an old catalogue that runs on a server of its own. On rainy days it becomes unbearably slow. On sunny days it is fine. Everybody laughs about it, and somebody has put a small umbrella on the server.</p>
<p>Aino does not laugh. More rain means more visitors, so more searches. But how many more? She counts in the log of the web server: 40 per minute on a dry day, 55 on a wet one. That is not even half as many more. And yet a search takes 11 seconds instead of 3.</p>
<p>She goes through the list of the sixty seconds. Memory: fine. Network: fine. Disk: <code>await</code> 1 millisecond, fine. Processor: four of them, 26 per cent busy. Fine? She types <code>mpstat -P ALL 1</code>. One at 92, three at 4. One till is open, and the whole town is queueing there.</p>
<p><code>perf</code> shows where the time goes: 80 per cent in a function with the name <code>normalize</code>. For every search the program goes through all 210,000 titles and changes the letters with dots into ones without, every single time. One search needs nearly one second of pure calculating. With 40 a minute the one processor is two thirds busy. With 55 it is at more than 90 per cent, and there it is, the bend in the curve. It has nothing to do with rain.</p>
<p>The author of the program is a retired librarian. She writes to him, with the picture attached. After two days he answers. He now changes the letters once, at night, and stores the result. A search takes 0.02 seconds. The umbrella is still lying on the server. In November, when it had been raining for three weeks, nobody noticed anything.</p>
<h3>A wrong belief: a hundred per cent means that it is overloaded</h3>
<p>A processor at 100 per cent can be the best thing in the world. If a computer is converting films overnight, it should be at 100, otherwise it would be a waste of time. The question is never only &ldquo;how busy&rdquo; but &ldquo;is somebody waiting because of it who should not be waiting&rdquo;. The other way round, a computer at 20 per cent can be unbearably slow, as in the library. Look at the queue, and look at the person who is standing in it.</p>
<h3>What you should take with you</h3>
<ul><li>First a number, then a guess, then a change, then the same number again.</li><li>Four resources, three questions each: how busy, is anybody queueing, are there errors.</li><li>Load always together with <code>nproc</code>. Ignore the first line of <code>vmstat</code>.</li><li><code>wa</code> and <code>b</code> high, processor idle: look at the disk, <code>await</code> and <code>aqu-sz</code>.</li><li>Many tiny trips are the most frequent reason for slowness, and the cheapest to repair.</li><li>Set up <code>sysstat</code> today, for the night about which somebody will ask you.</li></ul>
<p>Something for today: run the ten commands from the first list on your own computer, on a completely normal day, and save the output in a file with the name <code>normal.txt</code>. It takes a minute. One day it will be the most useful file that you have.</p>
''', kw=['SRE', 'latency objective', 'continuous profiling', 'Parca', 'Pyroscope', 'off-CPU analysis', 'queueing theory', 'load testing', 'NUMA', 'CPU frequency', 'I/O scheduler', 'tail latency', 'EEVDF', 'sched_ext', 'noisy neighbour'])

K.quiz('e', 'Which command shows the load averages?', ['free', 'uptime', 'df', 'lsblk'], 1, 'Also in /proc/loadavg.', '1, 5 and 15 minutes.')
K.quiz('e', 'What does the USE method check for every resource?', ['Users, Services, Events', 'Utilization, Saturation, Errors', 'Uptime, Swap, Energy', 'Updates, Security, Encryption'], 1, 'Three questions.', 'Brendan Gregg’s method.')
K.quiz('e', 'Which package gives iostat, mpstat, pidstat and sar on Ubuntu?', ['procps', 'sysstat', 'coreutils', 'util-linux'], 1, 'System statistics.', 'sudo apt install sysstat.')
K.quiz('e', 'What does the r column of vmstat count?', ['Reads per second', 'Tasks running or waiting for a CPU', 'RAM in use', 'Retransmits'], 1, 'The run queue.', 'Compare with the number of CPUs.')
K.quiz('m', 'Why does the first line of vmstat 1 look different from the rest?', ['It is a header', 'It is the average since boot', 'It is always zero', 'It is the maximum'], 1, 'vmstat(8).', 'Read the later lines.')
K.quiz('m', 'Load average is 8, the machine has 2 CPUs, id is 60 % and wa is 35 %. What is the likely cause?', ['CPU saturation', 'Tasks waiting for I/O in state D', 'Too little swap', 'A network loop'], 1, 'Linux counts D state in the load.', 'CPUs are idle, the disk is not.')
K.quiz('m', 'Which iostat column is the average time per request, including the queue?', ['%util', 'r_await and w_await', 'rkB/s', 'rrqm/s'], 1, 'Await.', 'In milliseconds.')
K.quiz('m', 'An NVMe SSD shows %util 100. What should you check before calling it saturated?', ['Nothing, it is full', 'await and aqu-sz, because the device serves many requests in parallel', 'The CPU temperature', 'The swap size'], 1, 'iostat(1) warns about this.', 'Parallel devices.')
K.quiz('m', 'mpstat shows CPU 0 at 100 % and CPU 1 to 7 idle. What does that suggest?', ['A disk problem', 'A single threaded hot spot', 'Memory leak', 'Nothing'], 1, 'One CPU.', 'More CPUs would not help.')
K.quiz('h', 'A program shows real 10 s, user 0.5 s, sys 0.3 s. Where did most of the time go?', ['In its own code', 'In the kernel', 'Waiting, for example for disk, network or a lock', 'In perf'], 2, 'real minus user minus sys.', 'Off-CPU time.')
K.quiz('h', 'Why is strace a poor choice on a busy production server?', ['It needs a reboot', 'It slows every system call of the traced program a lot', 'It only works on files', 'It cannot attach'], 1, 'ptrace stops at each call.', 'Use perf or eBPF.')
K.quiz('h', 'What does the width of a box in a flame graph show?', ['The time of day', 'How often that function was on the CPU in the samples', 'The memory use', 'The number of threads'], 1, 'Width, not colour.', 'Widest boxes are the hot spots.')
K.quiz('h', 'Which vmstat column shows time taken by the hypervisor for other VMs?', ['wa', 'st', 'sy', 'gu'], 1, 'Steal.', 'Cloud VMs.')
K.quiz('x', 'Where does sar read history from on Ubuntu 24.04?', ['/var/log/syslog', '/var/log/sysstat, filled by sysstat-collect.timer every 10 minutes', '/proc/history', 'journalctl'], 1, 'One file per day.', 'Set ENABLED="true" first.')

K.calc('e', 'A machine has 4 CPUs and a load average of 6. What is the load per CPU?', '1.5', 'Divide.', ['6 ÷ 4.', 'Above 1 means tasks wait.', eq('1.5 per CPU')], check=1.5)
K.calc('e', 'Two CPU bound workers run on 4 CPUs. About what percent does vmstat show as us?', '50', 'Share of all CPUs.', ['2 of 4 CPUs busy.', '2 ÷ 4 = 0.5.', eq('50 %')], check=50)
K.calc('m', 'dd copies 200000 bytes with bs=1. How many read and write calls does it make together, roughly?', '400000', 'One read and one write per block.', ['200000 blocks.', '× 2 calls each.', eq('400000 system calls')], check=400000)
K.calc('m', 'A disk does 400 requests per second, each with an average await of 50 ms. How many requests are in the queue and in service on average? (Little’s law)', '20', 'L = λ × W.', ['λ = 400 per second.', 'W = 0.05 s.', eq('400 × 0.05 = 20')], check=20)
K.calc('m', 'mpstat on an 8 CPU machine shows one CPU at 100 % and the rest idle. What is the overall %usr for all, roughly?', '12.5', 'Average over all CPUs.', ['100 ÷ 8.', 'The average hides the hot CPU.', eq('12.5 %')], check=12.5)
K.calc('h', 'A command shows real 12 s, user 3 s, sys 1 s on one thread. How many seconds did it spend off the CPU, waiting?', '8', 'real − user − sys.', ['12 − 3 − 1.', 'Waiting for I/O, network or locks.', eq('8 s')], check=8)
K.calc('x', 'sysstat collects every 10 minutes. How many samples does one day’s file hold?', '144', 'Minutes in a day.', ['24 × 60 = 1440 minutes.', '1440 ÷ 10.', eq('144 samples')], check=144)

K.must('Method', 'Turn “slow” into latency, throughput, utilization and saturation. USE: Utilization, Saturation, Errors for CPU, memory, disk and network. The 60 second checklist.')
K.must('CPU', 'Load average counts running, runnable and D state tasks: compare with nproc. vmstat r, us, sy, wa, st. mpstat -P ALL for one hot CPU, pidstat and top for the process.')
K.must('Disks', 'iostat -xz: r/s, w/s, kB/s, r_await and w_await, aqu-sz, %util. On SSDs %util 100 is not saturation, watch await and the queue.')
K.must('Where time goes', 'time: real, user, sys. strace -c counts system calls but slows the program. perf stat, top, record and report, flame graphs, eBPF tools from bpfcc-tools.')
K.must('History and fixes', 'sysstat with ENABLED="true", sar -u -r -q -d -n DEV and -f for an earlier day. Change one thing, measure again with the same tool.')

T = K.topic(
    slug='performance', topic='performance',
    step=(3, 'Containers and performance', 'lx-adv-3', 'Build a container from kernel features by hand, then find out why a system is slow with the right tools and method, and finish with a full revision of the course.', 'Expert'),
    title='Performance: find the bottleneck with USE, vmstat, iostat, perf and sar', short='Performance', badge='3.2', minutes=55, added='2026-11-24',
    lead='Turn “the server is slow” into numbers. Check CPU, memory, disk and network with the USE method, read vmstat, mpstat, pidstat and iostat, find where a program spends its time with strace and perf, and look back in time with sar.',
    desc='Latency, throughput, utilization and saturation, the USE method and the 60 second checklist, load average and the run queue, vmstat columns, mpstat and pidstat, iostat -x with await, aqu-sz and %util, time, strace -c and the cost of system calls, perf and flame graphs, eBPF tools, and sar history from sysstat.',
    summary='USE method, load average, vmstat, mpstat, pidstat, iostat, strace -c, perf, sar.',
    keywords=['performance', 'USE method', 'load average', 'vmstat', 'mpstat', 'pidstat', 'iostat', 'sar', 'sysstat', 'strace -c', 'perf', 'flame graph', 'eBPF', 'stress-ng', 'bottleneck'],
    recap='<p>Performance work measures before it changes anything. The USE method checks utilization, saturation and errors of CPU, memory, disk and network. Load average is compared with the number of CPUs, vmstat shows the run queue, swapping and the CPU split, mpstat and pidstat find the hot CPU and process, and iostat -x shows await and queue size per disk. time, strace -c and perf show where a program spends its time, and sar keeps the history.</p>')
