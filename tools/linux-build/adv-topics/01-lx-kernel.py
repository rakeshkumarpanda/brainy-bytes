# Internals and advanced 1.1: the kernel and system calls. What the kernel does, user space and kernel space, how a
# system call crosses the border, libc wrappers, errno, strace (-e, -f, -c, -o), ltrace, the virtual file systems
# /proc and /sys, kernel versions, modules (lsmod, modinfo, modprobe, modprobe.d), the kernel log and the command line.
# Sources: syscalls(2), syscall(2), intro(2), errno(3), strace(1), ltrace(1), proc(5), sysfs(5), uname(1), lsmod(8),
# modinfo(8), modprobe(8), modprobe.d(5), modules-load.d(5), dmesg(1), kernel.org documentation (admin-guide,
# filesystems/proc), The Linux Programming Interface (Kerrisk) chapters 2 and 3.
# Real boxes run strace 6.8 and Python 3 in the build container (Ubuntu 24.04) as the user learner, and a network
# namespace for /sys/class/net so that the build host’s own devices are not shown. The kernel release of the build
# host is never printed.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('layers', 'User space, kernel space and the system call', f'''
<h3>The counter in the archive</h3>
<p>In an old town archive the shelves are behind a wall. No visitor gets in there. In the wall there is a counter. You fill in a slip: &ldquo;Building plan, Mill Lane 4, to look at.&rdquo; The archivist reads the slip. Does this plan exist? Are you allowed to see it? Then they disappear between the shelves, and after a while a folder lies on the counter. Or they come back and say: &ldquo;There is no such plan.&rdquo; Or: &ldquo;This one is not open to the public.&rdquo;</p>
<p>You never touch the shelves yourself. That is not because anybody distrusts you in particular. It is because a hundred people come every day. If everybody went to the shelves and took things out, then after a week nobody would find anything any more.</p>
<p>Inside a Linux computer there is the same wall. In front of it are all the programs: your shell, the browser, the web server. This area is called user space. Behind it is the kernel, and only it touches the disk, the network card and the memory. The counter in between, the one place at which one can ask for something, is the system call, or syscall for short.</p>
{table(['The kernel manages', 'What that means', 'System calls you meet'], [
    ['processes', 'starts and stops programs and shares the CPUs between them', '<code>fork</code>, <code>execve</code>, <code>wait4</code>, <code>exit_group</code>, <code>kill</code>'],
    ['memory', 'gives each process its own address space', '<code>mmap</code>, <code>brk</code>, <code>munmap</code>'],
    ['files', 'one tree of names over many file systems (the VFS)', '<code>openat</code>, <code>read</code>, <code>write</code>, <code>close</code>, <code>stat</code>'],
    ['devices', 'drivers for disks, network cards, keyboards', '<code>ioctl</code>, plus read and write on device files'],
    ['networking', 'TCP/IP, sockets, the firewall', '<code>socket</code>, <code>connect</code>, <code>accept</code>, <code>sendto</code>'],
    ['security', 'users, permissions, capabilities, namespaces', '<code>setuid</code>, <code>capset</code>, <code>unshare</code>']])}
<p>There are about 400 different slips. Not more. Everything that a program has ever done on a Linux computer, every game, every film, every letter, was put together out of these. Open a file, read, write, start a child, send a packet. What happens between the slips is only arithmetic, and any program may do that by itself, on its own side of the wall.</p>
{steps('What happens in one call such as read()', [
    'The program calls <code>read(fd, buf, n)</code>, a normal C function in the C library (glibc on Ubuntu).',
    'glibc puts the system call number and the arguments in CPU registers and runs the <code>syscall</code> instruction. The CPU switches to kernel mode.',
    'The kernel checks the arguments (is fd open, may this process write to buf), does the work, and puts the result in a register.',
    'The CPU returns to user mode. On error the kernel returns a negative number, and glibc turns it into -1 plus a code in the variable <code>errno</code>.'])}
<p>The switch in the second step is done by the processor itself. It has two ways of working, a restricted one and one in which it may do everything. The instruction <code>syscall</code> switches over, but it does not jump to where the program would like it to. It jumps to the single place that the kernel has laid down, the counter. So nobody can cheat by coming in through a side door.</p>
<p>From this follows something that you notice every day without thinking about it. If a program goes mad, then that one program dies. The others do not notice, and the computer goes on running. In the days when there was no such wall, one faulty game was enough, and you had to switch everything off and on again.</p>
{play('lx-syscall')}
<p>Between your program and the counter there is usually a friendly helper, the C library, on most systems glibc. It fills in the slips for you. When a programmer writes <code>printf</code>, the library first collects the letters and only goes to the counter when a line is complete or its basket is full. So one line in a program does not mean one system call. Sometimes ten lines become a single one, and sometimes a single harmless line becomes fifty.</p>
<p>This helper is also the reason why a program from one distribution sometimes does not run on another. The kernel behind the wall is the same. But the helper in front of it is a different one, or an older one that does not know a certain form yet. The message is then something like <code>GLIBC_2.38 not found</code>. It has nothing to do with the kernel at all.</p>
<p>In the animation begin with <code>cat hello.txt</code>. Count how many times it goes to the counter for five letters. Then take <code>cat missing.txt</code> and look at what comes back: not a file but a code, and it is the program itself that turns it into the sentence that you know. With <code>echo hi &gt; out.txt</code> pay attention to who opens the file. It is not <code>echo</code>.</p>
''', kw=['kernel', 'user space', 'kernel space', 'kernel mode', 'system call', 'syscall', 'glibc', 'libc wrapper', 'errno', 'ENOENT', 'EACCES', 'VFS', 'monolithic kernel', 'execve', 'openat', 'read', 'write', 'mmap', 'fork'])

K.lesson('strace', 'Watching system calls with strace', f'''
<h3>Listening at the counter</h3>
<p>A program does not work and says nothing helpful about it. &ldquo;Error.&rdquo; &ldquo;Could not start.&rdquo; You do not have the source code. What now.</p>
<p>You sit down beside the counter and write down every slip. You do not know what the program is thinking. But you see everything that it asks for, and what it gets as an answer. That is what <code>strace</code> does. It is one of the most powerful tools in this course, and it is astonishing how few people know it.</p>
{cmdtable([
    ('strace CMD', 'Print every system call of a command, with arguments and results', 'strace ls'),
    ('strace -e trace=SET CMD', 'Only some calls: a list, or groups such as file, network, process, memory', 'strace -e trace=openat,read cat notes.txt'),
    ('strace -f CMD', 'Follow child processes too', 'strace -f bash script.sh'),
    ('strace -c CMD', 'Count calls and time instead of printing them', 'strace -c ls'),
    ('strace -o FILE CMD', 'Write the trace to a file, so it does not mix with the output', 'strace -o trace.txt make'),
    ('strace -p PID', 'Attach to a running process (needs root or the same user)', 'sudo strace -p 905'),
    ('ltrace CMD', 'Library calls instead of system calls', 'ltrace -e strlen echo hi')])}
{run('Read a file, fail on a missing one, and count the calls', """echo hello > hello.txt
strace -e trace=openat,read,write,close -o t1.txt cat hello.txt
sed -n '/hello.txt/,$p' t1.txt
strace -o t2.txt cat missing.txt
grep -e missing -e 'write(2' -e exit_group t2.txt
strace -c -o t3.txt ls > /dev/null
sort -k4 -n -r t3.txt | head -n 6""", note='The first trace shows the lines that matter: openat returns file descriptor 3, read copies the 6 bytes, write sends them to descriptor 1, and a read that returns 0 means end of file. (sed starts the listing at hello.txt and hides the loader opening libc and the locale files before it.) For a missing file, openat returns -1 with ENOENT, and cat writes the familiar message to descriptor 2 before exit_group(1). strace -c counts every call. Most of them happen before ls does any real work: the loader maps libc into memory (mmap), and the C library opens the locale files, which is where the failed openat calls come from.')}
<p>Read the first part like a dialogue. &ldquo;Please open hello.txt.&rdquo; &ldquo;Here, number 3.&rdquo; &ldquo;Please up to 131,072 bytes from number 3.&rdquo; &ldquo;Here are 6.&rdquo; &ldquo;Please write these 6 to number 1.&rdquo; &ldquo;Done, 6.&rdquo; &ldquo;More from number 3, please.&rdquo; &ldquo;0.&rdquo; The zero means: that was all, end of file. &ldquo;Close 3.&rdquo;</p>
<p>Why number 3? Because 0, 1 and 2 are already taken, by the input, the output and the error output. You know them from the chapter on redirection. The number is the lowest one that is free. So the first file that a program opens is nearly always number 3.</p>
<p>In the second part the answer is <code>-1 ENOENT</code>. &ldquo;No entry&rdquo;, there is nothing there. Then the program writes the error message, and to number 2. Look closely: it composes it out of three parts. The words &ldquo;No such file or directory&rdquo; do not come from <code>cat</code>. They belong to the code ENOENT, and that is why the same sentence appears in every program.</p>
{run('Find the config file a script is looking for', """printf '%s\\n' 'cfg=$HOME/.config/shop/app.conf' '[ -r "$cfg" ] && . "$cfg"' 'cat /etc/shop.conf 2>/dev/null || echo "no config found"' > app.sh
bash app.sh
strace -f -e trace=file -o t.txt bash app.sh
grep shop t.txt | sed 's/^[0-9]* *//'""", note='The script only says “no config found”. trace=file shows every call that takes a file name, and -f follows the cat child. The two ENOENT lines name the exact paths it tried, ~/.config/shop/app.conf and /etc/shop.conf. This trick works for any program that does not say where it looks: a missing library, a plugin folder or a certificate file. (sed removes the process id that -f puts in front of each line.)')}
<p>This box shows you the most useful application of all. The program says &ldquo;no config found&rdquo;. Which configuration, then? Where was it looking? The documentation does not say. <code>strace -e trace=file</code> does. The two lines with ENOENT are the two paths that it tried. You put your file in one of them, and it runs.</p>
<p>Remember this as a recipe: **program does not find something, <code>strace -f -e trace=file</code>, look for ENOENT.** It has saved many an evening.</p>
<p>And one more recipe, for programs that hang. The program is running, does nothing, and nobody knows what it is waiting for. Look up its number and type <code>sudo strace -p 905</code>. It sits down beside a counter that is already open. Very often you then see one single line that does not end: <code>connect(5, ...</code> or <code>read(3, </code>. It has handed in a slip and is waiting for the answer. The number tells you what it is waiting for, and with <code>ls -l /proc/905/fd/3</code> you see what is behind it: a file, a pipe, or a connection to a computer that has not existed since last week.</p>
{run('errno numbers and their messages', """python3 -c 'import errno, os
for n in (1, 2, 13, 17, 28): print(n, errno.errorcode[n], os.strerror(n))'""", note='These are the codes behind messages you see every day. EPERM and EACCES both mean “not allowed”: EPERM for actions only privileged processes may do, EACCES for missing file permissions. The full list is in man 3 errno, and the numbers are the same in every language.')}
<p>And while we are at it, two codes that are often confused. <code>EACCES</code>, &ldquo;Permission denied&rdquo;: the rights of the file do not allow it. So look with <code>ls -l</code>. <code>EPERM</code>, &ldquo;Operation not permitted&rdquo;: what you want is something that only root may do at all, no matter what the rights are. With the first one <code>chmod</code> helps. With the second one it does not.</p>
{note('strace slows a program down a lot, because the kernel stops it at every call. Use it to find out what a program does, not to measure how fast it is. On production servers, <code>perf trace</code> or eBPF tools such as <code>opensnoop</code> from bpfcc-tools watch the same calls with much less cost.', 'tip')}
''', kw=['strace', 'strace -e trace', 'strace -f', 'strace -c', 'strace -o', 'strace -p', 'trace=file', 'ltrace', 'errno', 'strerror', 'EPERM', 'EACCES', 'ENOENT', 'missing config file', 'perf trace', 'opensnoop', 'eBPF'])

K.lesson('proc', '/proc and /sys: the kernel as files', f'''
<h3>The window in the wall</h3>
<p>In the archive there is a pane of glass beside the counter. You may not go in, but you may look in. You see how many people are working, how full the shelves are, and who has just taken which folder.</p>
<p><code>/proc</code> and <code>/sys</code> are this window. They look like folders with files, but nothing of it lies on a disk. When you read a file there, the kernel writes its content at that very moment, only for you. That is why <code>ls -l</code> says size 0 for them, and still there is something in it.</p>
{table(['Path', 'What it shows'], [
    ['<code>/proc/PID/status</code>', 'name, state, parent, user ids, memory, capabilities of a process'],
    ['<code>/proc/PID/cmdline</code>, <code>environ</code>', 'the command line and the environment, separated by NUL bytes'],
    ['<code>/proc/PID/fd/</code>', 'one link per open file descriptor'],
    ['<code>/proc/PID/cwd</code>, <code>exe</code>', 'links to the current folder and the program file'],
    ['<code>/proc/self</code>', 'a link to the folder of whoever reads it'],
    ['<code>/proc/meminfo</code>, <code>loadavg</code>, <code>uptime</code>', 'memory, load average, seconds since boot (free, uptime and top read these)'],
    ['<code>/proc/cmdline</code>', 'the kernel command line from the boot loader'],
    ['<code>/proc/sys/</code>', 'kernel settings, the same as sysctl names with dots instead of slashes'],
    ['<code>/sys/class/net/</code>, <code>/sys/block/</code>', 'network interfaces and block devices with their properties']])}
<p>For every running process there is a folder with its number. In it there is almost everything that can be known about it. And now something that is a small revelation for many people: <code>ps</code>, <code>top</code>, <code>free</code>, <code>uptime</code>, all these tools have no secret knowledge. They read these files and present them nicely. You could write a <code>ps</code> of your own, in twenty lines of shell.</p>
{run('Look at a process from the inside', """grep -E '^(Name|State|Pid|PPid|Uid)' /proc/self/status
ls -l /proc/self/fd 9>&- | awk 'NR > 1 {print $1, $9, $10, $11}'
readlink /proc/self/exe
sleep 30 &
xargs -0 echo < /proc/$!/cmdline
ls /proc/$! | head -n 8
kill $!
cat /proc/sys/kernel/pid_max
cat /proc/sys/kernel/ostype""", note='/proc/self is a different folder for every reader. When grep reads it, the status is grep’s own: its name, state R (running), its process id and its parent, the shell. ls shows its own open descriptors: 0, 1 and 2, plus 3 for the folder it is reading. Here 0, 1 and 2 are a socket and pipes, because this page is built by a program, not in a terminal. In a terminal all three point to /dev/pts/N. cmdline separates the words with NUL bytes, which xargs -0 reads. pid_max is the highest process id before numbers start again from the bottom. The build container uses the kernel default 32768, while Ubuntu 24.04 raises it to 4194304 at boot with /usr/lib/sysctl.d/50-pid-max.conf.')}
<p><code>/proc/self</code> is a mirror. Everybody who looks in sees themselves. When <code>grep</code> reads the status, it sees that the name is grep and that it is running. When <code>ls</code> lists the open files, it sees its own, and among them as number 3 precisely the folder that it is listing at that moment.</p>
<p>In practice three of the files are the most useful. <code>cwd</code> tells you in which folder a program is standing. <code>exe</code> tells you which program file it really is, even if somebody has given it a harmless name. And <code>environ</code> contains the environment with which it was started. If somebody says &ldquo;but I have set the variable&rdquo;, you can look at whether it arrived.</p>
<p>Some of these windows can also be opened. Under <code>/proc/sys</code> there are settings into which root may write. <code>echo 1 &gt; /proc/sys/net/ipv4/ip_forward</code> turns your computer into a router, at once and without a restart. You did precisely this in the chapter on networking, there with <code>sysctl -w net.ipv4.ip_forward=1</code>. These are two ways of writing the same thing. The dots in the name are the slashes in the path. And here too it is gone after the next start, unless it is written down in <code>/etc/sysctl.d</code>.</p>
{run('/sys inside a small network namespace', """ip netns add lab
ip -n lab link add veth0 type veth peer name veth1
ip netns exec lab ls /sys/class/net
ip netns exec lab cat /sys/class/net/veth0/mtu
ip netns exec lab cat /sys/class/net/veth0/operstate
ip -n lab link set veth0 up
ip -n lab link set veth1 up
ip netns exec lab cat /sys/class/net/veth0/operstate
ip netns delete lab""", note='Every interface has a folder in /sys/class/net with one small file per property, which is where ip and other tools read them. The box uses a network namespace so you see only its own interfaces, lo and a veth pair (ip netns exec mounts a matching /sys). operstate changes from down to up when both ends of the pair are up.', root=True)}
<p><code>/sys</code> is the same window from the side of the devices. One folder for every network card, and in it one small file for every property. <code>operstate</code> says <code>down</code>, then the cable is switched on, and the same file says <code>up</code>. Nobody has written to it. It is not a note. It is a view.</p>
''', kw=['/proc', 'procfs', '/proc/PID', '/proc/self', '/proc/PID/status', '/proc/PID/cmdline', '/proc/PID/fd', '/proc/PID/environ', '/proc/meminfo', '/proc/loadavg', '/proc/cmdline', '/proc/sys', 'sysfs', '/sys', '/sys/class/net', 'pid_max', 'operstate', 'virtual file system'])

K.lesson('modules', 'Kernel versions, modules and the kernel log', f'''
<h3>The travelling craftspeople</h3>
<p>The kernel cannot know everything by heart. There are tens of thousands of devices, printers, cameras, network cards, and in your computer there are perhaps thirty of them. It would be foolish always to carry the instructions for all of them around in memory.</p>
<p>So most of them are lying in a cupboard, <code>/lib/modules</code>. If you plug in a USB stick, the kernel notices: somebody of the kind &ldquo;storage&rdquo; has arrived. The right module is fetched from the cupboard, takes its place in the kernel, and works from now on as if it had always been there. When it is no longer needed, it can leave.</p>
{cmdtable([
    ('uname -r, uname -a', 'Kernel release, and everything uname knows', 'uname -r'),
    ('lsmod', 'Loaded modules, their size and who uses them (reads /proc/modules)', 'lsmod | head'),
    ('modinfo NAME', 'File, description, license, parameters of a module', 'modinfo ext4'),
    ('modprobe NAME, modprobe -r NAME', 'Load a module with the modules it needs, or remove it', 'sudo modprobe wireguard'),
    ('/etc/modules-load.d/*.conf', 'Modules to load at every boot, one name per line', 'echo wireguard | sudo tee /etc/modules-load.d/wg.conf'),
    ('/etc/modprobe.d/*.conf', 'Options and blacklists for modules', 'blacklist pcspkr'),
    ('dmesg, journalctl -k', 'The kernel ring buffer: drivers, disks, out of memory kills', 'sudo dmesg -T | tail'),
    ('cat /proc/cmdline', 'Boot options the kernel got from GRUB', 'cat /proc/cmdline')])}
{steps('How Linux grows without a reboot', [
    'Linux is a <b>monolithic</b> kernel: drivers and file systems run inside the kernel, in kernel space. To keep the kernel small, most of them are built as <b>loadable modules</b>, files ending in <code>.ko</code> (or .ko.zst, compressed) under <code>/lib/modules/$(uname -r)/</code>.',
    'When the system finds new hardware, udev asks the kernel to load the matching module. modprobe looks the name up in <code>modules.dep</code> and loads the modules it depends on first.',
    'Settings for a module go in a file in /etc/modprobe.d/, such as <code>options kvm_intel nested=1</code>. A <code>blacklist NAME</code> line stops automatic loading.',
    'The kernel package (linux-image on Ubuntu) brings the kernel and its modules for one release. Old releases stay installed until apt autoremove, so you can boot an older one from the GRUB menu if a new one fails.'])}
<p>One word in the first step deserves attention: monolithic. The modules work inside the wall, with all rights. They are not visitors but employees. A faulty module can therefore bring the whole computer to a standstill, and a malicious one can do anything. That is why modules are signed, and why you should only load ones whose origin you know.</p>
<p>There were other ideas. In a microkernel the drivers sit outside as well, and if one of them crashes, it is started again. Tidier, but there are far more trips to the counter. In 1992 there was a famous argument about this on the internet between a professor and a student from Helsinki. The student was called Linus Torvalds, and his kernel was monolithic.</p>
{shape('Ubuntu kernel release names', """6.8.0-48-generic
│ │ │  │   └── flavour: generic, lowlatency, aws, azure, ...
│ │ │  └────── Ubuntu’s build number of this release
│ │ └───────── patch level from kernel.org (0 here)
│ └─────────── minor version
└───────────── major version""", note='Ubuntu 24.04 LTS started with the 6.8 kernel and later offers newer ones through the HWE (hardware enablement) packages. A reboot is needed to run a new kernel, and /var/run/reboot-required says so after an update.')}
<p>From the version number you can tell whom to ask. The part in front comes from the kernel itself, the part behind from the distribution. An Ubuntu 24.04 with 6.8 is not &ldquo;outdated&rdquo; because there is already a 7.4 outside. The distribution takes the repairs for holes from the new versions and builds them into the old one, for years. So you get safety without surprises.</p>
{note('Kernel messages are key in a crisis: “Out of memory: Killed process”, I/O errors from a failing disk, a driver that crashed. dmesg shows them since boot. On Ubuntu reading it needs sudo (kernel.dmesg_restrict = 1). journalctl -k -b -1 shows the kernel messages of the boot before, which helps after a crash.', 'tip')}
<p>The kernel&rsquo;s own diary is <code>dmesg</code>. If something is wrong with the hardware, it is written there and usually only there. A disk that is dying does not send an e-mail. It says &ldquo;I/O error&rdquo; in the kernel log, for weeks, and waits for somebody to read it.</p>
''', kw=['uname -r', 'kernel release', 'kernel module', 'loadable module', '.ko', 'lsmod', 'modinfo', 'modprobe', 'modprobe -r', 'modules.dep', 'modprobe.d', 'blacklist', 'modules-load.d', 'udev', 'dmesg', 'journalctl -k', 'dmesg_restrict', '/proc/cmdline', 'linux-image', 'HWE kernel', 'monolithic kernel'])

K.lesson('practice', 'Practice: explore the kernel through /proc', f'''
<h3>Your turn</h3>
<p>You question the kernel, without a single special tool, only with <code>cat</code> and <code>grep</code>. After every answer think about which command you know shows the same thing in a prettier form.</p>
{lab('Kernel facts from /proc', [
    ('Print the kernel release.', 'uname -r', [{'out': r'^6\.8\.0'}]),
    ('Show the kernel version line from /proc.', 'cat /proc/version', [{'out': '^Linux version'}]),
    ('Show the boot options the kernel got.', 'cat /proc/cmdline', [{'out': 'root=UUID='}]),
    ('Count the CPUs.', 'nproc', [{'out': r'^\d+$'}]),
    ('Show the line MemTotal of /proc/meminfo.', 'grep MemTotal /proc/meminfo', [{'out': r'^MemTotal:\s+\d+ kB'}]),
    ('Show the load averages.', 'cat /proc/loadavg', [{'out': r'^\d+\.\d\d \d+\.\d\d \d+\.\d\d'}]),
    ('Print the process id of your shell.', 'echo $$', [{'out': r'^\d+$'}]),
    ('Show the lines Name, State and PPid of /proc/self/status.', "grep -E '^(Name|State|PPid)' /proc/self/status", [{'out': r'PPid:\s+\d+'}]),
    ('List the open file descriptors of your shell with ls -l.', 'ls -l /proc/$$/fd', [{'out': r'255 -> /dev/pts/0'}]),
    ('Print the program file behind /proc/self/exe.', 'readlink /proc/self/exe', [{'out': 'readlink$'}]),
    ('Show the highest possible process id.', 'cat /proc/sys/kernel/pid_max', [{'out': r'^\d+$'}])])}
''', kw=['/proc lab', 'kernel lab', 'meminfo practice', 'proc self practice'])

K.lesson('levels', 'The kernel from school to research', f'''
<h3>New rooms behind the counter</h3>
<p>For a long time one rule applied: whoever wants something in the kernel to be different has to build a new kernel. With eBPF this has changed. You can hand a tiny program in at the counter, and the kernel runs it itself, on its side of the wall. Before that it is checked strictly. It must be certain that it comes to an end, and that it does not reach anywhere where it is not allowed.</p>
<p>With this one can look on while the computer is running at full speed: which file is being opened by whom, where does time get lost, which packets come in. Without slowing anybody down, as strace does. Many of the newer tools for observation, for networks between containers and for security are built on it.</p>
{ladder(
    '<p>The kernel is the boss of the computer: it decides which program runs, keeps programs from touching each other’s memory, and talks to the hardware. Programs ask it for help with system calls.</p>',
    '<p>Use strace to see what programs ask for, read process and system state in /proc, devices in /sys, settings with sysctl, and manage modules with modprobe. Read the kernel log after crashes and keep at least one older kernel installed.</p>',
    '<p>Kernel and platform teams build their own kernels with extra patches, tune scheduler and memory settings, use live patching (Canonical Livepatch, kpatch) to fix security holes without a reboot, and observe production with perf and eBPF tools such as bpftrace. Container platforms rely on namespaces, cgroups and seccomp filters that limit which system calls a program may make.</p>',
    '<p>Research looks at new kernel designs (microkernels such as seL4, which is formally verified, unikernels and library operating systems), Rust in the Linux kernel (merged in 6.1), io_uring, which queues system calls in shared memory to avoid the cost of crossing into the kernel, and the security of the user and kernel border after attacks such as Meltdown and Spectre.</p>')}
{scene('the program that hung at start-up', '<p>After a move to new servers, an in-house reporting tool hung for exactly 30 seconds every time it started, and then worked. Its logs showed nothing. An admin ran it under <code>strace -f -tt -e trace=network</code> and saw a connect() to an old licence server address that no longer existed, which waited until the timeout. The address came from a forgotten line in /etc/hosts. Fixing that line made the tool start in under a second.</p>')}
<h3>Why the wall is never knocked down</h3>
<p>It has often been suggested that one could do without the wall. Without it everything would be a little faster. There are small devices in which this is so, a washing machine for example, in which only one single program is running, written by one single company.</p>
<p>On your computer programs by hundreds of strangers are running at the same time, and a web page can start one that you have never seen before. The wall is the promise that this is all right. A program can ask for whatever it likes. It is the kernel that decides, and with every single slip it looks at who is asking. The rights of files, the users, the containers, the firewall, everything that you have learned in this course about &ldquo;may&rdquo; and &ldquo;may not&rdquo; is checked here, at this counter, and nowhere else.</p>
<h3>A second example: the label printer that lost its voice</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a nursery for perennials near Aarhus, thousands of plant labels are printed every day in spring. The program for it comes from a company that no longer exists. In March the computer is replaced by a new one. The program starts, and when printing it says: &ldquo;Init failed (7)&rdquo;. Nothing else.</p>
<p>Signe has no source code and no manual. A 7 can mean anything. She types <code>strace -f -o trace.txt ./labels</code>, presses Print, and closes it. The file has 9,000 lines. She does not read them. She looks for the end, for the place shortly before the message is written: <code>grep -n "Init failed" trace.txt</code>, and then reads the twenty lines above.</p>
<p>There it stands. <code>openat(AT_FDCWD, "/usr/share/fonts/truetype/shop/label7.ttf", O_RDONLY) = -1 ENOENT</code>. The program is looking for a font. On the old computer somebody had copied it into this folder, probably ten years ago. The 7 in the message has nothing to do with it.</p>
<p>She fetches the file from the old computer, puts it in precisely this place, and the printer begins to rattle. On a note that she puts in the folder beside it she writes what she did and why. She has solved the problem without understanding the program at all. She only listened to what it asked for.</p>
<h3>A wrong belief: system calls are slow and must be avoided</h3>
<p>You often read that one should make as few system calls as possible. It is true that a trip to the counter costs more than a calculation at one&rsquo;s own desk, about a tenth of a millionth of a second. If a program fetches a file letter by letter, with a trip for each, it becomes painfully slow. That is why programs read in large pieces, as <code>cat</code> did with 131,072 bytes. But nobody needs to be afraid of a single call. In the time in which you blink there is room for more than a million. The question is not &ldquo;how do I avoid them&rdquo; but &ldquo;do I carry one brick each time, or a whole wheelbarrow&rdquo;.</p>
<h3>What you should take with you</h3>
<ul><li>Programs ask, the kernel acts. In between is the system call, and there is no other way.</li><li><code>strace</code> writes down every question with its answer. You do not need any source code for it.</li><li>For a file that is not found: <code>strace -f -e trace=file</code>, then look for ENOENT.</li><li>EACCES: rights of the file. EPERM: something for root only.</li><li><code>/proc</code> and <code>/sys</code> are views into the running kernel. <code>ps</code>, <code>top</code> and <code>free</code> read them as well.</li><li>Drivers are modules and work with all rights. What they have to say is in <code>dmesg</code>.</li></ul>
<p>Something for today: type <code>strace -c ls</code>. At the end you get a table of how often the program was at the counter. Then <code>strace -e trace=openat ls</code> and look at which files it opens before it does anything for you at all. You will see that even the smallest command goes through half the house first.</p>
''', kw=['microkernel', 'seL4', 'unikernel', 'Rust for Linux', 'io_uring', 'live patching', 'Livepatch', 'kpatch', 'eBPF', 'bpftrace', 'seccomp', 'Meltdown', 'Spectre'])

K.quiz('e', 'Which program has full control of the hardware?', ['bash', 'The kernel', 'systemd', 'The BIOS'], 1, 'The core.', 'Everything else runs in user space.')
K.quiz('e', 'How does a program ask the kernel to open a file?', ['It writes to the disk itself', 'With a system call such as openat', 'Through /etc/fstab', 'With sudo'], 1, 'Ask the kernel.', 'libc wraps it in open().')
K.quiz('e', 'Which tool prints the system calls of a command?', ['top', 'strace', 'grep', 'lsmod'], 1, 'System call trace.', 'strace CMD.')
K.quiz('e', 'Where does Linux show a folder for every running process?', ['/var/run', '/proc', '/sys', '/tmp'], 1, 'Processes.', 'Named after the process id.')
K.quiz('m', 'A system call fails. What does the C library function usually return?', ['0', '-1, with the reason in errno', 'NULL always', 'It exits the program'], 1, 'Minus one.', 'errno holds a code such as ENOENT.')
K.quiz('m', 'What does ENOENT mean?', ['Permission denied', 'No such file or directory', 'Disk full', 'File exists'], 1, 'No entry.', 'errno 2.')
K.quiz('m', 'Which strace option also follows child processes?', ['-c', '-f', '-o', '-p'], 1, 'Fork.', 'Needed for scripts.')
K.quiz('m', 'What is /proc/self?', ['The root folder', 'A link to the /proc folder of the process that reads it', 'The kernel itself', 'The first process'], 1, 'Whoever reads it.', 'So cat /proc/self/status shows cat.')
K.quiz('m', 'Which command loads a module with the modules it depends on?', ['insmod', 'modprobe', 'lsmod', 'modinfo'], 1, 'Probe.', 'It reads modules.dep.')
K.quiz('h', 'Why do the files in /proc show size 0 in ls -l?', ['They are empty', 'The kernel makes their content at the moment you read them', 'They are broken links', 'Only root can see the size'], 1, 'Virtual.', 'No disk space is used.')
K.quiz('h', 'What is the difference between EPERM and EACCES?', ['None', 'EPERM: only a privileged process may do it, EACCES: file permissions forbid it', 'EPERM is for networks', 'EACCES means the file is missing'], 1, 'Privilege or permission.', 'errno 1 and 13.')
K.quiz('h', 'How do you stop a module from loading automatically?', ['Delete it', 'A blacklist line in a file in /etc/modprobe.d/', 'chmod 000 on it', 'Remove it from /proc/modules'], 1, 'Blacklist.', 'modprobe -r removes it now.')
K.quiz('h', 'Why does strace -c ls show many mmap calls?', ['ls is slow', 'The loader maps libc and other libraries into memory before main() runs', 'ls reads every file', 'mmap is how ls prints'], 1, 'Before main.', 'mprotect follows.')
K.quiz('x', 'What does io_uring change about system calls?', ['Nothing', 'Requests go through rings in shared memory, so many I/O operations need few or no border crossings', 'It removes the kernel', 'It only works for networking'], 1, 'Shared rings.', 'Less cost per operation.')

K.calc('e', 'strace -c counted 17 mmap, 8 close and 7 fstat calls. How many is that together?', '32', 'Add them.', ['17 + 8 = 25.', '25 + 7.', eq('32 calls')], check=32)
K.calc('e', 'A program has file descriptors 0, 1 and 2 open and opens two files. Which number does the second file get?', '4', 'Lowest free number.', ['The first file gets 3.', 'The second gets the next free one.', eq('fd 4')], check=4)
K.calc('m', 'A system call costs about 100 ns. A program makes 2 million of them. How many milliseconds is that?', '200', 'Multiply, then convert.', ['2 000 000 × 100 ns = 200 000 000 ns.', '1 ms = 1 000 000 ns.', eq('200 ms')], check=200)
K.calc('m', 'read() asks for 131072 bytes at a time. How many reads does cat need for a 1 MiB file, not counting the last empty read?', '8', 'Divide.', ['1 MiB = 1048576 bytes.', '1048576 ÷ 131072.', eq('8 reads')], check=8)
K.calc('h', '/proc/uptime shows 268860 seconds. How many whole days is that?', '3', 'Seconds per day.', ['A day has 86400 seconds.', '268860 ÷ 86400 = 3.1.', eq('3 days')], check=3)
K.calc('h', 'MemTotal is 8048304 kB and MemAvailable is 5563880 kB. What percent is available, rounded?', '69', 'Divide and times 100.', ['5563880 ÷ 8048304 = 0.691.', '× 100.', eq('69 %')], check=69)
K.calc('x', 'strace makes a program 40 times slower. Normally it runs in 0.5 s. How long under strace?', '20', 'Multiply.', ['0.5 s × 40.', 'That is why strace is not for timing.', eq('20 s')], check=20)

K.must('Two worlds', 'The kernel runs in kernel mode with full control. Programs run in user space and ask with system calls, wrapped by libc. Errors return -1 with errno (ENOENT, EACCES, EPERM).')
K.must('strace', 'strace -e trace=file|network|process, -f for children, -c to count, -o FILE, -p PID. Look for -1 ENOENT to find missing files.')
K.must('/proc', '/proc/PID/status, cmdline, environ, fd/, cwd, exe. /proc/self. meminfo, loadavg, uptime, cmdline. /proc/sys equals sysctl.')
K.must('/sys', 'Devices and drivers as small files, for example /sys/class/net/IFACE/mtu and operstate.')
K.must('Modules', 'uname -r, lsmod, modinfo, modprobe and modprobe -r, /etc/modprobe.d (options, blacklist), /etc/modules-load.d, dmesg and journalctl -k.')

T = K.topic(
    slug='kernel-syscalls', topic='kernel-syscalls',
    step=(1, 'Kernel and processes', 'lx-adv-1', 'Look under the shell: how programs ask the kernel for everything with system calls, how the kernel shows its state in /proc and /sys, and how processes are born, run and die.', 'Expert'),
    title='The kernel and system calls: strace, /proc, /sys and modules', short='Kernel and system calls', badge='1.1', minutes=55, added='2026-11-24',
    lead='See how every program depends on the kernel: what crosses the border between user space and kernel space, how to watch it with strace, how the kernel shows its state in /proc and /sys, and how modules add drivers while it runs.',
    desc='What the kernel manages, user space and kernel space, system calls and libc wrappers, errno, strace with -e, -f, -c and -o, ltrace, /proc per process and system wide, /proc/sys, /sys, kernel releases, lsmod, modinfo, modprobe, modprobe.d and the kernel log, with real strace runs on Ubuntu 24.04.',
    summary='User and kernel space, system calls, strace, /proc, /sys, modules.',
    keywords=['kernel', 'system call', 'syscall', 'strace', 'ltrace', 'errno', '/proc', '/sys', 'procfs', 'sysfs', 'kernel module', 'modprobe', 'lsmod', 'dmesg', 'uname'],
    recap='<p>Programs run in user space and get everything from the kernel through system calls, which libc wraps and which return -1 and an errno on failure. strace shows those calls and quickly reveals missing files. The kernel shows processes and settings in /proc, devices in /sys, and loads drivers as modules with modprobe.</p>')
