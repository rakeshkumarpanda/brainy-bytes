# Internals and advanced 2.2: memory. Virtual address spaces, pages and page tables, the layout of a process
# (/proc/PID/maps), VSZ and RSS, demand paging and page faults, copy on write after fork, PSS, reading free and
# /proc/meminfo, reclaim of page cache, swap and swappiness, overcommit, the OOM killer and oom_score_adj, memory
# limits with cgroups and systemd, and pressure stall information.
# Sources: proc(5) (maps, smaps_rollup, status, meminfo, oom_score_adj, pressure), mmap(2), brk(2), fork(2), free(1),
# vmstat(8), getrusage(2), the kernel documentation (admin-guide/mm/concepts.rst, admin-guide/sysctl/vm.rst
# swappiness and overcommit_memory, mm/overcommit-accounting.rst, accounting/psi.rst, admin-guide/cgroup-v2.rst
# memory.max and memory.events), systemd.resource-control(5) MemoryMax=, the Ubuntu Server guide.
# Real boxes run Python in the build container: a 1 GiB mapping that is only partly touched, copy on write after
# fork, the memory map of grep, and a real OOM kill inside a memory cgroup with a 100 MiB limit. The build container
# still uses cgroup v1, so that box names the v1 files and the lesson explains the v2 files of Ubuntu 24.04.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('virtual', 'Virtual memory, pages and page faults', f'''
<h3>The hotel with the numbered keys</h3>
<p>A large hotel gives every guest a booklet with room vouchers. In it are vouchers numbered from 1 to 1,000. Every guest has a voucher with the number 7. Of course they do not all sleep in the same room. At the reception there is a separate list for each guest: &ldquo;Mr Aalto, voucher 7, that is room 312.&rdquo; &ldquo;Mrs Bakker, voucher 7, that is room 85.&rdquo; The guests know nothing of this. They only ever say &ldquo;seven&rdquo;, and each arrives in their own bed.</p>
<p>And because experience shows that nobody uses all their vouchers, the hotel only reserves a room when somebody comes with the voucher. So it can hand out far more vouchers than it has rooms.</p>
<p>That is virtual memory. Every program believes that it has the entire memory to itself, from address 0 up to a gigantic number. In truth there is a list for each one, the page table, which translates its addresses into real places. The voucher is a page of 4 KiB. The room is a frame, a piece of real RAM of the same size. And the translation is done by the processor itself, billions of times per second.</p>
{table(['Term', 'Meaning'], [
    ['page and frame', 'a 4 KiB piece of virtual memory, and the 4 KiB piece of RAM that holds it'],
    ['VSZ (VmSize)', 'all virtual memory the process has mapped, used or not'],
    ['RSS (VmRSS)', 'the part that is in RAM right now, shared pages included'],
    ['minor page fault', 'the page gets a frame without disk I/O (a fresh zero page, or a page already in the cache)'],
    ['major page fault', 'the page must be read from disk (swap or a file), which takes milliseconds'],
    ['ASLR', 'address space layout randomisation: the kernel puts stack, heap and libraries at random addresses each run (kernel.randomize_va_space = 2)']])}
<p>What is all this effort for? For three things at once. Protection: no guest can get into the room of another, since there is no voucher in their booklet that leads there. Order: every program is laid out in the same way, no matter what else is running at the moment. And saving: whatever nobody uses does not take up any space.</p>
{play('lx-vm')}
<p>In the animation begin with &ldquo;allocate, then use&rdquo;. Watch the moment at which the program asks for memory: at the top pages appear, and at the bottom, in the RAM, nothing happens. Only when it writes something does a frame get occupied. After that take the other three. In each one another trick can be seen, and each will have a lesson of its own.</p>
{run('Map 1 GiB, use 200 MiB, and count the page faults', """cat > lazy.py <<'EOF'
import mmap, resource

def show(label):
    with open("/proc/self/status") as f:
        v = {k: x.split()[0] for k, x in (l.split(":", 1) for l in f) if k in ("VmSize", "VmRSS")}
    faults = resource.getrusage(resource.RUSAGE_SELF).ru_minflt
    print(f"{label:<17} VmSize {int(v['VmSize']) // 1024:>5} MiB  VmRSS {int(v['VmRSS']) // 1024:>4} MiB  faults {faults}")

show("start")
m = mmap.mmap(-1, 1024 * 2**20)
show("1 GiB mapped")
for i in range(0, 200 * 2**20, 4096):
    m[i] = 1
show("200 MiB touched")
m.close()
show("unmapped")
EOF
python3 lazy.py""", note='Mapping 1 GiB raises VmSize by 1024 MiB at once, but RSS stays the same, because no page has a frame yet. Writing one byte in every 4 KiB page of the first 200 MiB causes one minor page fault per page: 200 × 256 = 51200 more faults, and RSS grows by 200 MiB. Unmapping gives everything back. This demand paging is why VSZ alone says little about how much RAM a program really needs.')}
<p>Here you can read off the hotel trick in numbers. After the request VmSize jumps to 1,058 MiB. VmRSS stays at 10. A gigabyte of vouchers and not one single room. Then 200 MiB are touched, and RSS goes to 210.</p>
<p>Now look at the column &ldquo;faults&rdquo;: 52,162 minus 962 makes 51,200. And 200 MiB divided by 4 KiB is exactly 51,200. For every page that was touched for the first time there was one page fault. The word sounds like a mishap, but it is entirely normal. The guest comes with a voucher for which no room has been assigned yet, the reception assigns one, and the guest notices nothing.</p>
<p>From this follows the first practical rule. If you look in <code>top</code>, look at RES and not at VIRT. Some programs show 70 gigabytes under VIRT on a computer with 8. Those are vouchers.</p>
<p>And where do the vouchers come from at all? A program asks for them with the system calls that you met two chapters ago, <code>mmap</code> for large pieces and <code>brk</code> for the heap. In most languages you never see this. If you write <code>data = bytearray(...)</code> in Python, the language does it for you. But there is a second thing that surprises many people. If a program gives memory back, RES often hardly sinks. The library keeps the pieces for next time, as you do not throw away a cardboard box straight after unpacking. So a high RES does not yet mean a leak. Only one that rises and rises does.</p>
{run('The memory map of a process', """grep -E 'grep|heap|stack|vdso|libc' /proc/self/maps | awk '{print $1, $2, $6}'""", note='Each line of /proc/PID/maps is one mapping: an address range, the permissions (r read, w write, x execute, p private copy on write), and what is behind it. The program file appears several times, once per part: code is r-xp, data rw-p. [heap] grows with brk and [stack] with function calls, and [vdso] is a small piece of kernel code mapped into every process so that calls such as clock_gettime need no system call. The addresses change on every run because of ASLR.')}
<p>This is the booklet of one single process, <code>grep</code>. You see its program file, its heap, on which it puts whatever it needs in the course of its work, the C library, and at the very bottom the stack, on which it notes where it was. Look at the letters. <code>r-x</code> may be executed but not written. <code>rw-</code> may be written but not executed. Never both at once. If an attacker manages to smuggle something in as data, it still cannot be run.</p>
<p>If you call the command twice, the addresses are different each time. This is intentional. An attacker who has to know where something is lying has to guess anew every time.</p>
''', kw=['virtual memory', 'virtual address space', 'page', 'page frame', 'page table', 'MMU', 'VSZ', 'RSS', 'VmSize', 'VmRSS', 'page fault', 'minor fault', 'major fault', 'demand paging', 'mmap', 'brk', 'heap', 'stack', '/proc/PID/maps', 'vdso', 'ASLR', 'randomize_va_space'])

K.lesson('cow', 'Copy on write and shared memory', f'''
<h3>One newspaper for two</h3>
<p>Two flatmates subscribe to one newspaper. Both read it. As long as they only read, one copy is enough. Only when one of them wants to solve the crossword puzzle do they make a photocopy of this one page. The rest they still share.</p>
<p>You remember that <code>fork</code> makes a copy of the whole process. If a database with 20 gigabytes copies itself, that ought to take forever. It takes a few milliseconds. The kernel copies only the list, not the rooms. Both lists point to the same frames, and all of them are marked as &ldquo;for reading only&rdquo;. Only when one of the two wants to write does the kernel step in, copy this one page and let them continue. This is called copy on write.</p>
{run('fork shares pages until someone writes', """cat > cow.py <<'EOF'
import os, resource

def faults():
    return resource.getrusage(resource.RUSAGE_SELF).ru_minflt

data = bytearray(100 * 2**20)
pid = os.fork()
if pid == 0:
    before = faults()
    total = sum(data[::4096])
    after_read = faults()
    for i in range(0, 40 * 2**20, 4096):
        data[i] = 1
    print(f"child: reading 100 MiB caused {after_read - before} faults")
    print(f"child: writing 40 MiB caused {faults() - after_read} faults", flush=True)
    os._exit(0)
os.waitpid(pid, 0)
EOF
python3 cow.py""", note='After fork the child shares all 100 MiB with its parent. Reading every page costs almost nothing (the few faults come from Python’s own work). Writing 40 MiB causes about 40 × 256 = 10240 faults, one per page, because each written page must first be copied into a frame of the child’s own. The other 60 MiB stay shared. (flush=True matters here: os._exit skips the normal clean-up that would empty Python’s output buffer.)')}
<p>The child reads all 100 MiB and causes 31 faults, that is practically none. Everything is already there. Then it writes 40 MiB, and there are 10,259. Do the sum: 40 MiB divided by 4 KiB is 10,240. Page by page, only what was really altered.</p>
{table(['Memory that is shared', 'Example'], [
    ['code of programs and libraries', 'every bash process uses the same frames for /usr/bin/bash and libc'],
    ['copy on write pages after fork', 'web server workers forked from one master'],
    ['shared memory', 'shm_open, /dev/shm, PostgreSQL shared_buffers'],
    ['the page cache', 'a file read by ten programs is in RAM only once']])}
<p>This idea of sharing is everywhere. On your computer there are perhaps forty programs running that all need the same C library. It is in memory once. Forty lists point there.</p>
<p>And that is why one cannot simply add up. If you sum up the column RSS over all the processes, you get more than is built into the computer. Every one of the forty counts the shared library for itself. It is as if forty people were asked how many swimming pools are in their town, and one added up the answers.</p>
{cmdtable([
    ('grep -E "^(Rss|Pss)" /proc/PID/smaps_rollup', 'RSS, and PSS, where each shared page is divided among the processes that share it', 'grep -E "^(Rss|Pss)" /proc/$$/smaps_rollup'),
    ('ps -o pid,vsz,rss,comm', 'VSZ and RSS in KiB per process', 'ps -o pid,vsz,rss,comm -C nginx'),
    ('ps aux --sort=-rss | head', 'The biggest users of RAM first', 'ps aux --sort=-rss | head -n 5'),
    ('pmap -x PID', 'The mappings with their RSS, a friendlier view of maps', 'pmap -x $$ | tail -n 3')])}
<p>The first line has the honest number. PSS divides every shared page by the number of those who share it. If you add up all the PSS, it comes out right.</p>
<p>There is a well-known surprise that follows from copying on write. A database makes a copy of itself for a backup, and in this way it sees a frozen state that it can write to disk in peace. Meanwhile the original goes on working and changes pages. Every changed page now exists twice. In the worst case, if everything is altered while the backup is running, the memory needed doubles. Many a Redis server has died at three in the morning in this way, on a computer on which there was plenty of room during the day.</p>
{note('Adding up the RSS of every process counts shared pages many times, so the sum can be bigger than the RAM in the machine. Use PSS when you need a fair total per program, or look at the cgroup’s memory.current for a whole service.', 'tip')}
''', kw=['copy on write', 'COW', 'fork memory', 'shared pages', 'shared memory', 'shm', '/dev/shm', 'PSS', 'smaps_rollup', 'pmap', 'ps --sort=-rss', 'vsz rss', 'shared libraries'])

K.lesson('free', 'Reading free, meminfo and swap', f'''
<h3>The full shelf that is really empty</h3>
<p>This lesson is for everybody who has ever thought: &ldquo;My server has only 200 megabytes free, I have to buy more memory.&rdquo;</p>
{shape('free -h on the practice server', """               total        used        free      shared  buff/cache   available
Mem:           7.7Gi       2.1Gi       3.0Gi       120Mi       2.6Gi       5.3Gi
Swap:          2.0Gi          0B       2.0Gi""", note='This is what free -h prints in the practice shell. used is memory programs hold, buff/cache is the page cache and kernel buffers, and available estimates how much new programs can get without swapping, cache that can be dropped included. A server with little free but plenty available is healthy.')}
<p>Look at the three numbers on the right. <code>free</code>: 3.0. <code>buff/cache</code>: 2.6. <code>available</code>: 5.3. The column with the name &ldquo;free&rdquo; is not the one that answers your question.</p>
<p>Think of a tray on a desk again, as in the last chapter. The kernel has all the files that were read recently lying around on the free space. If somebody asks for one again, it is there immediately. If a program needs the space, the kernel pushes them aside, in a thousandth of a second, since they are on the disk anyway. This space is occupied and at the same time available.</p>
<p>A computer that has been running for a week therefore always has a small number under <code>free</code>. That is a good sign. It would be a pity about every gigabyte that lies there uselessly. What you want to know stands under <code>available</code>.</p>
{table(['/proc/meminfo line', 'Meaning'], [
    ['MemTotal, MemFree', 'all usable RAM, and RAM that holds nothing at all'],
    ['MemAvailable', 'the kernel’s estimate of memory available for new work (what free calls available)'],
    ['Buffers, Cached', 'block device buffers and the page cache'],
    ['Dirty, Writeback', 'cache pages waiting to be written, and pages being written now'],
    ['AnonPages', 'memory with no file behind it: heaps and stacks'],
    ['SwapTotal, SwapFree', 'swap space and how much of it is unused'],
    ['Committed_AS, CommitLimit', 'memory promised to programs, and the limit used when overcommit is strict (mode 2)']])}
<p>These are the numbers behind it, in detail. Two of them are worth remembering. <code>Dirty</code> is what is still lying on the tray for the cellar. If it is large, do not pull the plug. <code>AnonPages</code> is what belongs to the programs themselves and cannot simply be thrown away, since it is not on any disk. If that is growing day after day, some program has a leak.</p>
<p>The second line belongs to the hotel. With <code>overcommit_memory</code> at 0 the kernel gives out vouchers generously and only refuses the obviously absurd. With 2 it never gives out more than it can keep. That sounds more honest, but then programs fail that ask for a great deal and use hardly any of it, and that is most of them. Leave it at 0, unless the documentation of your database expressly says something else.</p>
{table(['Setting', 'Default on Ubuntu 24.04', 'What it does'], [
    ['<code>vm.swappiness</code>', '60', '0 to 200: how much the kernel prefers swapping anonymous pages over dropping cache. Lower it on databases, raise it with zram'],
    ['<code>vm.overcommit_memory</code>', '0', '0 heuristic overcommit, 1 always allow, 2 never promise more than CommitLimit'],
    ['<code>vm.vfs_cache_pressure</code>', '100', 'how eagerly the kernel frees cached inodes and folder entries'],
    ['<code>vm.min_free_kbytes</code>', 'set at boot from RAM size', 'memory the kernel keeps free for emergencies']])}
<p>About the first line people have been arguing for twenty years. <code>swappiness</code> does not say from when on the computer swaps, as you often read. It says what the kernel would rather do when space gets tight: push aside pages of programs or throw away files from the tray. With 60 it does both, with a preference for the files. For most computers this is fine. Do not turn it because somebody on the internet has done so.</p>
{steps('Is the machine short of memory', [
    'Look at <code>available</code> in free -h, not at free. Under about 10 % of total means pressure.',
    'Run <code>vmstat 1 5</code>. Non-zero <b>si</b> and <b>so</b> (swap in and out) in every line means the machine swaps all the time.',
    'Read <code>/proc/pressure/memory</code>. The some avg10 value is the share of the last 10 seconds in which at least one task waited for memory.',
    'Search the kernel log: <code>journalctl -k | grep -i "out of memory"</code>.',
    'Find the biggest users with <code>ps aux --sort=-rss | head</code> or <code>systemd-cgtop -m</code> per service.'])}
<p>The third step names a newer number that is better than all the older ones: pressure. It does not ask how much is occupied. It asks how much of the time somebody had to wait because of it. That is the question that you really mean. A computer can be 95 per cent occupied and feel fine. If <code>some avg10</code> says 20, then in the last ten seconds somebody was waiting for memory in a fifth of the time, and you feel that.</p>
''', kw=['free', 'free -h', 'available memory', 'buff/cache', '/proc/meminfo', 'MemAvailable', 'MemFree', 'Dirty', 'AnonPages', 'Committed_AS', 'swap', 'swappiness', 'vm.swappiness', 'overcommit_memory', 'vfs_cache_pressure', 'min_free_kbytes', 'vmstat si so', 'PSI', '/proc/pressure/memory', 'memory pressure'])

K.lesson('oom', 'The OOM killer and memory limits', f'''
<h3>When every guest comes on the same day</h3>
<p>The hotel has handed out more vouchers than it has rooms. On most days that goes well. But then comes the day of the great trade fair, and everybody turns up with their voucher. The reception first clears out the storerooms. Then it puts a few guests who are asleep in the annexe. And if even that is no longer enough, somebody has to go.</p>
<p>This is the moment of the OOM killer. OOM stands for &ldquo;out of memory&rdquo;. It is not a fault and not malicious. It is the last way out, before nothing works at all any more.</p>
{steps('What happens when memory runs out', [
    'The kernel first reclaims: it drops clean page cache, writes dirty pages back, and swaps anonymous pages out if there is swap.',
    'If that is not enough, the <b>OOM killer</b> (out of memory) gives every process a badness score, mainly from how much memory it uses, adjusted by <code>/proc/PID/oom_score_adj</code> from −1000 (never kill) to 1000 (kill first). <code>/proc/PID/oom_score</code> shows the result.',
    'It sends SIGKILL to the process with the highest score. The shell shows “Killed” and status 137, and the kernel log has a line “Out of memory: Killed process PID (name)”.',
    'With a cgroup memory limit, the same happens inside the group only: the service that hit its own limit is killed, and the rest of the machine is fine.'])}
<p>Whom does it hit? The largest one. This is reasonable, since most space becomes free that way. But the largest one on a database server is the database. So often it is precisely the most important program that dies, although the actual culprit was a small script that has got out of control.</p>
<p>And notice how it dies: with signal 9, without any warning. In its own log there is nothing. The last entry is a completely normal one, and then silence. If you see something like this, &ldquo;simply gone, no error message&rdquo;, look at once into the kernel log: <code>journalctl -k | grep -i "out of memory"</code>.</p>
{run('A real OOM kill inside a 100 MiB memory cgroup', """mkdir /sys/fs/cgroup/memory/demo
echo 100M > /sys/fs/cgroup/memory/demo/memory.limit_in_bytes
cat /sys/fs/cgroup/memory/demo/memory.limit_in_bytes
bash -c 'echo $$ > /sys/fs/cgroup/memory/demo/cgroup.procs
exec python3 -c "
a = bytearray(50 * 2**20); print(\\"50 MiB ok\\", flush=True)
b = bytearray(200 * 2**20); print(\\"250 MiB ok\\")"'
echo "status $?"
grep oom_kill /sys/fs/cgroup/memory/demo/memory.oom_control
rmdir /sys/fs/cgroup/memory/demo""", note='The bash moves itself into the cgroup and then becomes Python (exec). The first 50 MiB fit inside the 100 MiB limit. The next 200 MiB do not, so the kernel kills Python with SIGKILL, and the shell reports status 137. The cgroup counts the kill (oom_kill 1), while the rest of the machine never noticed. The build container uses the older cgroup v1 files. On Ubuntu 24.04, which uses cgroup v2, the limit is the file memory.max and the kill count is in memory.events.', root=True)}
<p>In this box it is done on purpose, in a small fenced-off area with 100 MiB. The first 50 fit in. With the next 200 it is over. <code>Killed</code>, status 137, and you know this number by now: 128 plus 9.</p>
<p>The important thing about it is what did not happen. The computer had plenty of memory left. The fence was full, not the meadow. Nobody else was affected. The box uses the older form of these fences. On a new system, Ubuntu 26.04 for example, only the second version exists, and there the file is called <code>memory.max</code>. You will build such a fence yourself in the next chapter.</p>
{shape('Limits for a service on Ubuntu 24.04 (systemctl edit shop.service)', """[Service]
MemoryHigh=800M
MemoryMax=1G
MemorySwapMax=0
OOMScoreAdjust=500""", note='MemoryHigh slows the service down and reclaims its memory hard when it goes above 800M. MemoryMax is the hard limit where the OOM killer acts inside the service. OOMScoreAdjust makes it the preferred victim if the whole machine runs out. systemctl status shows the memory in use and the peak, and systemd-cgtop shows all services.')}
<p>And this is how you set it up in everyday life, with four lines for a service. <code>MemoryHigh</code> is the yellow line. From there on the service is slowed down and has to tidy up. <code>MemoryMax</code> is the red one. <code>OOMScoreAdjust</code> says how gladly one sacrifices this one. For the database put minus 900, for the report in the night 500. So you decide who has to go, on a quiet afternoon, and not the kernel at three in the morning.</p>
{note('Java, Node.js and databases manage their own heaps. Set their limits (for example -Xmx for Java, --max-old-space-size for Node.js, shared_buffers for PostgreSQL) below the cgroup limit, or the kernel will kill them before they get a chance to clean up.', 'warn')}
''', kw=['OOM killer', 'out of memory', 'oom_score', 'oom_score_adj', 'OOMScoreAdjust', 'Killed', 'exit 137', 'cgroup memory limit', 'memory.max', 'memory.events', 'memory.limit_in_bytes', 'MemoryMax', 'MemoryHigh', 'MemorySwapMax', 'systemd-cgtop', 'reclaim', 'Xmx'])

K.lesson('practice', 'Practice: check memory on the practice server', f'''
<h3>Your turn</h3>
<p>You find out how much memory the practice server has, how much of it is really available, and how large your own shell is. Before you look: guess how much RAM a shell occupies that is doing nothing.</p>
{lab('Memory facts', [
    ('Show memory and swap in human units.', 'free -h', [{'out': r'^Mem:\s+\S+Gi'}]),
    ('Show the MemAvailable line of /proc/meminfo.', 'grep MemAvailable /proc/meminfo', [{'out': r'^MemAvailable:\s+\d+ kB'}]),
    ('Show the VmSize and VmRSS lines of your shell (PID in $$).', "grep -E '^(VmSize|VmRSS)' /proc/$$/status", [{'out': r'VmRSS:\s+\d+ kB'}]),
    ('Show pid, vsz, rss and comm of your processes.', 'ps -o pid,vsz,rss,comm', [{'cmd': r'ps\s+-o\s+\S*rss'}]),
    ('Show the current swappiness with sysctl.', 'sysctl vm.swappiness', [{'out': r'^vm\.swappiness = 60$'}]),
    ('Show the overcommit mode.', 'sysctl vm.overcommit_memory', [{'out': r'^vm\.overcommit_memory = 0$'}]),
    ('Try to set swappiness to 10 as yourself.', 'sysctl -w vm.swappiness=10', [{'out': 'permission denied'}]),
    ('Set it to 10 with sudo.', 'sudo sysctl -w vm.swappiness=10', [{'out': r'^vm\.swappiness = 10$'}]),
    ('Read the value straight from /proc/sys.', 'cat /proc/sys/vm/swappiness', [{'out': '^10$'}]),
    ('Show the oom_score_adj of your shell.', 'cat /proc/$$/oom_score_adj', [{'out': '^0$'}]),
    ('Find the OOM kill in the kernel log (reading it needs sudo).', 'sudo journalctl -k | grep -i "out of memory"', [{'out': 'Killed process 2261'}])])}
''', kw=['memory lab', 'free practice', 'sysctl practice', 'swappiness practice', 'oom practice'])

K.lesson('levels', 'Memory from school to research', f'''
<h3>Larger pages</h3>
<p>4 KiB per page was generous in 1985. A database with 100 gigabytes today needs 26 million of them, and just as many lines in the list. The processor has a small notepad for the translations that it has just needed, the TLB. It holds a few thousand entries. If the program jumps back and forth between millions of pages, the notepad is of no use to it, and it has to look up the long list every time.</p>
<p>For this there are huge pages of 2 MiB or even 1 GiB. One line instead of 512. Linux can even do it by itself for suitable programs. For databases and virtual machines it can bring several per cent, for a laptop you do not notice it. And sometimes it does harm, when a program uses only a corner of every large page.</p>
{ladder(
    '<p>RAM is the computer’s fast working memory. Each program thinks it has its own memory, and the operating system quietly hands out real memory only for the parts it uses. When memory is full, the system can park unused parts on the disk (swap).</p>',
    '<p>Read free (watch available), meminfo, VSZ and RSS, maps and smaps_rollup, understand page faults and copy on write, set swappiness and overcommit with sysctl, recognise OOM kills (status 137, kernel log) and set MemoryMax for services.</p>',
    '<p>Performance engineers use huge pages (2 MiB and 1 GiB, transparent huge pages) for databases and virtual machines, NUMA placement with numactl on servers with several CPU sockets, zram and zswap for compressed swap, systemd-oomd with PSI to act before the kernel OOM killer does, and tools such as perf, bpftrace and valgrind to find leaks and faults.</p>',
    '<p>Research looks at memory tiering with CXL attached memory and persistent memory, multi-generational LRU (MGLRU, in Linux 6.1) for better reclaim decisions, memory safety (Rust, hardware tagging such as ARM MTE), and attacks on memory hardware such as Rowhammer, which flips bits in neighbouring rows of DRAM.</p>')}
{scene('the nightly report that killed the database', '<p>Every night at 02:00 the PostgreSQL server of a shop restarted. The kernel log showed “Out of memory: Killed process (postgres)”. A new reporting job ran on the same machine and loaded a whole table into memory, but the OOM killer chose postgres because it used the most RAM. The team put the job in its own systemd service with MemoryMax=2G, set OOMScoreAdjust=-900 on PostgreSQL, and the next night only the report hit its limit, while the database stayed up.</p>')}
<h3>Swap as an early warning</h3>
<p>Is swap good or bad? The question is put wrongly. A little of it occupied, and nothing moving: that is healthy. The kernel has carried away pages that nobody has touched for days, the start-up code of a service for instance, and there is more room for the tray. What matters is the traffic. In <code>vmstat 1</code> these are the columns <code>si</code> and <code>so</code>, swapped in and swapped out. If both are above zero in every line, pages are being carried back and forth without a pause, and the computer is occupied with carrying instead of working.</p>
<p>That is also why a server without any swap is not automatically faster. It merely has no transition. With swap it becomes slow first, and somebody notices. Without it everything runs perfectly until the second in which the OOM killer comes.</p>
<h3>A second example: the ferry timetable at the lake</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a lake in Småland a small server shows the ferry timetable on eleven screens at the landing stages. It has 2 gigabytes of memory. Every six or seven days, always at night, the screens go black. In the morning somebody restarts it, and it is fine again.</p>
<p>Tuva looks at it on a Thursday. <code>free -h</code>: free 90 megabytes. &ldquo;There we have it, too little memory,&rdquo; says a colleague and wants to order more. Tuva points to the last column: available 1.1 gigabytes. Now, on Thursday, nothing is short.</p>
<p>She does not look at one number but at how it moves. A line in the crontab: every hour date and time and the largest process, <code>ps -eo rss,comm --sort=-rss | head -2 | tail -1</code>, into a file. On Monday she reads it. The program for the screens: Thursday 210 megabytes, Friday 480, Saturday 750, Sunday 1,020. 270 a day, as even as the hand of a clock. That is not a need. That is a leak.</p>
<p>In the kernel log stands the night of the week before: &ldquo;Out of memory: Killed process 802 (timetable)&rdquo;.</p>
<p>The company that wrote the program promises a repair &ldquo;in the next version&rdquo;. In the meantime Tuva writes two lines in the service: <code>MemoryMax=900M</code> and <code>Restart=always</code>. If it happens now, then it happens inside the fence, and after two seconds the program is there again. On top of that she adds a timer that restarts it every night at 3.30, when no ferry is running. The screens have not been black since. She did not buy any memory.</p>
<h3>A wrong belief: cleaning the memory makes the computer faster</h3>
<p>There is a command, <code>echo 3 &gt; /proc/sys/vm/drop_caches</code>, and there are people who have it run every hour so that &ldquo;more is free&rdquo;. Afterwards the number under <code>free</code> is beautifully large. And everything is slower, since all the files that were lying ready to hand now have to be fetched from the disk again. It is as if somebody were to clear your desk every hour and carry everything back to the cellar. For measuring disks the command is useful. For everything else leave it alone.</p>
<h3>What you should take with you</h3>
<ul><li>Every process has its own booklet of addresses. The page table translates them into real RAM.</li><li>Asking for memory costs nothing. Only touching it does. So look at RES and not at VIRT.</li><li><code>fork</code> shares everything until somebody writes.</li><li><code>available</code> is the number that counts. A small <code>free</code> is normal.</li><li>Killed without a word, status 137: look in the kernel log.</li><li>Decide beforehand who has a fence and who is protected, with <code>MemoryMax</code> and <code>OOMScoreAdjust</code>.</li></ul>
<p>Something for today: type <code>free -h</code> and write down <code>available</code>. Then open your browser with ten pages, and look again. Close it and look a third time. You will see that <code>free</code> does not come all the way back, but <code>available</code> does. The difference is the tray on the desk, and it now contains the browser, in case you want it again.</p>
''', kw=['huge pages', 'transparent huge pages', 'THP', 'NUMA', 'numactl', 'zram', 'zswap', 'systemd-oomd', 'MGLRU', 'CXL', 'memory tiering', 'valgrind', 'memory leak', 'Rowhammer', 'ARM MTE'])

K.quiz('e', 'How big is a normal memory page on x86-64 Linux?', ['512 bytes', '4 KiB', '1 MiB', '64 KiB'], 1, 'Four kilobytes.', 'Huge pages are 2 MiB or 1 GiB.')
K.quiz('e', 'Which column of free shows memory new programs can really get?', ['free', 'available', 'shared', 'total'], 1, 'Available.', 'It counts cache that can be dropped.')
K.quiz('e', 'What is swap?', ['Extra CPU', 'Disk space that holds memory pages the kernel moved out of RAM', 'A backup', 'A file system'], 1, 'Pages on disk.', 'Slow, but better than a crash.')
K.quiz('e', 'Which signal does the OOM killer send?', ['SIGTERM', 'SIGKILL', 'SIGHUP', 'SIGSTOP'], 1, 'No mercy.', 'Status 137.')
K.quiz('m', 'A program maps 1 GiB but uses 10 MiB. What does RSS show?', ['1 GiB', 'About 10 MiB plus its code', '0', '2 GiB'], 1, 'Resident pages only.', 'VSZ shows the 1 GiB.')
K.quiz('m', 'What is a page fault?', ['A bug', 'A trap when a page has no frame yet or is read only, handled by the kernel', 'A disk error', 'A full page table'], 1, 'Normal and frequent.', 'Minor or major.')
K.quiz('m', 'Why is free memory low on a healthy Linux server?', ['A leak', 'Spare RAM is used as page cache and given back when needed', 'Swap is off', 'The kernel reserves it'], 1, 'Cache.', 'Watch available.')
K.quiz('m', 'What does oom_score_adj -1000 do?', ['Kills it first', 'The OOM killer never chooses this process', 'Limits it to 1000 KiB', 'Nothing'], 1, 'Protection.', 'Range -1000 to 1000.')
K.quiz('m', 'Which sysctl sets how eagerly the kernel swaps?', ['vm.dirty_ratio', 'vm.swappiness', 'kernel.pid_max', 'vm.overcommit_memory'], 1, 'Swap.', 'Default 60.')
K.quiz('h', 'After fork, when are pages copied?', ['At once', 'Only when parent or child writes to them (copy on write)', 'Never', 'At exec'], 1, 'On write.', 'Reads share the frame.')
K.quiz('h', 'Why can the RSS of all processes add up to more than the RAM?', ['A kernel bug', 'Shared pages are counted in every process that uses them', 'Swap is included', 'RSS is in bits'], 1, 'Double counting.', 'Use PSS for fair totals.')
K.quiz('h', 'vmstat shows non-zero si and so in every line. What does that mean?', ['The disk is fast', 'The machine swaps in and out all the time and needs more RAM or less load', 'Swap is off', 'CPU is idle'], 1, 'Swap in, swap out.', 'Thrashing.')
K.quiz('h', 'Which systemd setting sets a hard memory limit for a service?', ['LimitNOFILE=', 'MemoryMax=', 'CPUQuota=', 'Nice='], 1, 'Max.', 'Uses the cgroup memory.max.')
K.quiz('x', 'What does vm.overcommit_memory = 2 change?', ['Disables swap', 'The kernel refuses allocations beyond CommitLimit instead of promising more than it has', 'Doubles RAM', 'Turns off the OOM killer for root'], 1, 'Strict accounting.', 'malloc can fail early.')

K.calc('e', 'How many 4 KiB pages are in 1 MiB?', '256', 'Divide.', ['1 MiB = 1024 KiB.', '1024 ÷ 4.', eq('256 pages')], check=256)
K.calc('e', 'A program touches 200 MiB, one page fault per 4 KiB page. How many faults?', '51200', 'Pages in 200 MiB.', ['256 pages per MiB.', '200 × 256.', eq('51200 faults')], check=51200)
K.calc('m', 'MemTotal is 8 GiB and MemAvailable is 0.6 GiB. What percent is available?', '7.5', 'Divide and times 100.', ['0.6 ÷ 8 = 0.075.', '× 100.', eq('7.5 %')], check=7.5)
K.calc('m', 'A page table entry is 8 bytes and maps 4 KiB. How many KiB of entries are needed to map 1 GiB?', '2048', 'Pages times 8 bytes.', ['1 GiB has 262144 pages.', '262144 × 8 = 2097152 bytes.', eq('2048 KiB')], check=2048)
K.calc('h', 'A minor fault takes 0.5 µs and a major fault 5 ms. How many times slower is a major fault?', '10000', 'Same units first.', ['5 ms = 5000 µs.', '5000 ÷ 0.5.', eq('10000 times')], check=10000)
K.calc('h', 'Ten forked workers share 300 MiB of code. RSS counts it in each. How many MiB does the RSS total overstate?', '2700', 'Counted 10 times, exists once.', ['10 × 300 = 3000 MiB counted.', 'Really 300 MiB.', eq('3000 − 300 = 2700 MiB')], check=2700)
K.calc('x', 'With 2 MiB huge pages instead of 4 KiB pages, how many times fewer pages map the same memory?', '512', 'Divide the page sizes.', ['2 MiB = 2048 KiB.', '2048 ÷ 4.', eq('512 times fewer')], check=512)

K.must('Virtual memory', 'Own address space per process, 4 KiB pages, page tables and the MMU. VSZ is mapped, RSS is in RAM. Minor and major page faults. /proc/PID/maps, ASLR.')
K.must('Sharing', 'fork shares pages copy on write, code and libraries are shared, the page cache holds a file once. PSS in smaps_rollup divides shared pages.')
K.must('Reading memory', 'free -h: watch available. /proc/meminfo, vmstat si and so, /proc/pressure/memory, ps aux --sort=-rss.')
K.must('Settings', 'sysctl vm.swappiness (60), vm.overcommit_memory (0), sysctl -w as root, files in /etc/sysctl.d.')
K.must('OOM', 'Reclaim, then the OOM killer sends SIGKILL (status 137, kernel log). oom_score_adj -1000 to 1000. Per service limits with MemoryMax= and MemoryHigh= (cgroup memory.max).')

T = K.topic(
    slug='memory', topic='memory',
    step=(2, 'Files and memory inside', 'lx-adv-2', 'See what files and memory really are to the kernel: inodes, links and open descriptors, the page cache, virtual memory, swapping and the OOM killer.', 'Expert'),
    title='Memory: virtual memory, page faults, swap and the OOM killer', short='Memory', badge='2.2', minutes=55, added='2026-11-24',
    lead='Understand how Linux hands out memory: virtual address spaces and pages, page faults and copy on write, what free and meminfo really say, swap and swappiness, and how the OOM killer and cgroup limits decide who dies when memory runs out.',
    desc='Virtual address spaces, pages and page tables, VSZ and RSS, demand paging with a real 1 GiB mapping, copy on write after fork, /proc/PID/maps and smaps_rollup, free and /proc/meminfo, swappiness and overcommit with sysctl, pressure stall information, the OOM killer, oom_score_adj, and a real OOM kill in a memory cgroup.',
    summary='Pages, page faults, VSZ and RSS, copy on write, free, swap, OOM killer, MemoryMax.',
    keywords=['virtual memory', 'page fault', 'VSZ', 'RSS', 'PSS', 'copy on write', 'free', 'meminfo', 'swap', 'swappiness', 'overcommit', 'OOM killer', 'oom_score_adj', 'cgroup', 'MemoryMax'],
    recap='<p>Each process has its own virtual address space, and pages get real frames only when they are touched, through page faults. fork shares pages until they are written. free’s available column, meminfo and vmstat tell whether memory is short. When reclaim and swap are not enough, the OOM killer sends SIGKILL, so give services their own limits with MemoryMax.</p>')
