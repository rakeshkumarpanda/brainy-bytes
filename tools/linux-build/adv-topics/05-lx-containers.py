# Internals and advanced 3.1: containers under the hood. What a container is (a process with namespaces, cgroups,
# capabilities, seccomp and its own root file system), the eight namespace types, /proc/PID/ns, unshare and nsenter,
# a hand made container from busybox, chroot and pivot_root, overlayfs layers and whiteouts, cgroups v1 and v2 (pids,
# memory, cpu), systemd slices, capabilities (file capabilities, getcap, setcap, capsh), seccomp, rootless
# containers with user namespaces, and how Docker, Podman, containerd and runc fit together.
# Sources: namespaces(7), pid_namespaces(7), network_namespaces(7), user_namespaces(7), unshare(1), nsenter(1),
# lsns(8), chroot(8), pivot_root(2), cgroups(7), the kernel documentation (admin-guide/cgroup-v2.rst,
# filesystems/overlayfs.rst), capabilities(7), getcap(8), setcap(8), capsh(1), seccomp(2), systemd.resource-control(5),
# the OCI runtime specification, docker-run(1) and podman-run(1) for the options named.
# Real boxes run in the build container as root: unshare with a busybox root file system, overlayfs with a whiteout,
# a pids cgroup with a limit of 5, and a file capability that lets the user learner bind port 80. The container uses
# cgroup v1, so that box names the v1 files, and the lesson explains the v2 layout that Ubuntu 24.04 uses.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('what', 'A container is a process with its own view', f'''
<h3>The guest room with the painted window</h3>
<p>A family rents out a room in their house. They want the guest to feel as though they were in a house of their own. So the room has its own number on the door, 1. It has a small kitchenette. The door to the family&rsquo;s part is hidden behind a curtain, and the guest does not even know that it is there. If they call &ldquo;hello, is anybody here?&rdquo;, only they themselves answer.</p>
<p>But it is the same house. The same heating, the same roof, the same foundations. If the heating fails, the guest is cold as well. And the family see the guest coming and going at any time.</p>
<p>That is a container. Many people think of a small computer inside the computer. This is not the case. In the kernel there is no such thing as a container at all. There is no command for it, no object, no entry. There is only a completely ordinary process that has been given a curtain, a small kitchenette and a limit for electricity. All three are old Linux features that you can use one at a time, and in this chapter you will do so. At the end you will have built a container by hand, without Docker.</p>
{table(['Building block', 'What it gives the container', 'Chapter'], [
    ['namespaces', 'its own view: PIDs, network, host name, mounts, users, IPC', 'this one'],
    ['a root file system', 'the image: its own /bin, /etc and libraries, often as overlayfs layers', 'this one'],
    ['cgroups', 'limits and accounting for CPU, memory, PIDs and I/O', 'this one and 2.2'],
    ['capabilities', 'only some of root’s powers, even for root inside', 'this one'],
    ['seccomp', 'a filter of allowed system calls', '1.1'],
    ['LSM (AppArmor, SELinux)', 'rules for which files and actions are allowed', 'admin 4.3']])}
<p>Three of these are enough for the basic idea, and it is worth saying them aloud. Namespaces decide what a process can see. cgroups decide how much it can use. Capabilities and seccomp decide what it is allowed to do.</p>
{table(['Namespace', 'Flag', 'Isolates'], [
    ['mnt', '<code>--mount</code>', 'the list of mounts'],
    ['uts', '<code>--uts</code>', 'host name and domain name'],
    ['ipc', '<code>--ipc</code>', 'System V IPC and POSIX message queues'],
    ['pid', '<code>--pid</code>', 'process ids, the inside starts at 1'],
    ['net', '<code>--net</code>', 'interfaces, addresses, routes, firewall, ports'],
    ['user', '<code>--user</code>', 'user and group ids: root inside can be an unprivileged user outside'],
    ['cgroup', '<code>--cgroup</code>', 'the view of the cgroup tree'],
    ['time', '<code>--time</code>', 'the boot and monotonic clocks (Linux 5.6)']])}
<p>Eight curtains, each for something different. You already know one of them well. In the chapter on networking you played with <code>ip netns</code> the whole time: that was the <code>net</code> namespace, a network card of one&rsquo;s own, a route of one&rsquo;s own, a firewall of one&rsquo;s own. And in the chapter on processes the zombies ran around behind a <code>pid</code> curtain, in which our bash was number 1.</p>
{play('lx-ns')}
<p>In the animation you put a container together yourself. Choose one curtain at first, only the host name for example, and look at what the process inside sees. Almost everything is still the host. Then add the process numbers, the network, the files. With each one the world inside gets a little smaller, until the process is convinced that it is alone.</p>
{note('Containers share the host’s kernel. A container cannot run a different kernel, a kernel bug can be a way out of every container, and a container built for x86-64 does not run on ARM. Virtual machines each run their own kernel, which is stronger isolation at a higher cost.', 'warn')}
<p>This note is the most important difference from a virtual machine. A virtual machine is a house of its own, with its own heating. It takes a minute until it is warm, and it costs a gigabyte. A container starts in a tenth of a second and costs almost nothing, since there is nothing to start: it is a process. But for this it shares the heating. If there is a hole in the kernel, it is a hole for everybody.</p>
''', kw=['container', 'namespace', 'mount namespace', 'UTS namespace', 'IPC namespace', 'PID namespace', 'network namespace', 'user namespace', 'cgroup namespace', 'time namespace', 'container vs virtual machine', 'shared kernel', 'isolation'])

K.lesson('handmade', 'A container by hand: unshare, chroot and /proc/PID/ns', f'''
<h3>Building one yourself</h3>
{cmdtable([
    ('ls -l /proc/PID/ns', 'The namespaces of a process, as links with an inode number', 'ls -l /proc/$$/ns'),
    ('lsns', 'All namespaces on the system and their first process', 'sudo lsns -t net'),
    ('unshare FLAGS CMD', 'Run a command in new namespaces', 'sudo unshare --uts --pid --fork --mount-proc bash'),
    ('nsenter -t PID FLAGS CMD', 'Run a command inside the namespaces of a running process', 'sudo nsenter -t 4242 --net ip addr'),
    ('chroot DIR CMD', 'Run a command with DIR as its root folder', 'sudo chroot rootfs /bin/sh'),
    ('docker inspect -f "{{.State.Pid}}" NAME', 'The host PID of a container, to use with nsenter', 'sudo nsenter -t $(docker inspect -f "{{.State.Pid}}" web) --net ss -tln')])}
<p><code>unshare</code> is the command that sets up curtains. The name says: do not share this any longer. <code>nsenter</code> is the opposite. It slips behind a curtain that already exists. This is useful more often than you would think. In many containers there is no <code>ip</code>, no <code>ss</code>, nothing at all with which one could look for a fault. With <code>nsenter --net</code> you take your tools into its network.</p>
{run('Build a tiny container from busybox', """cd "$(mktemp -d)"
mkdir -p rootfs/bin rootfs/proc
cp /bin/busybox rootfs/bin/
chroot rootfs /bin/busybox --install -s /bin
ls rootfs/bin | wc -l
readlink /proc/self/ns/uts
readlink /proc/self/ns/pid
printf '%s\\n' 'mount -t proc proc /proc' 'hostname box' 'echo "hostname: $(hostname)"' 'readlink /proc/self/ns/uts' 'readlink /proc/self/ns/pid' 'ps' 'ip link' 'ls /' > rootfs/init.sh
cat rootfs/init.sh
unshare --mount --uts --ipc --net --pid --fork chroot rootfs /bin/sh /init.sh
hostname | grep -c box""", note='busybox is one static program that acts as sh, ps, ls, ip and hundreds more, so one file makes a working root file system. Inside, the namespace links show different inode numbers than outside, which proves they are new namespaces. The shell is PID 1, ps lists only the two processes of the container, ip link shows only lo, switched off, and ls / shows only bin, proc and the script. The host name box exists only inside: the last line counts 0 matches outside. Real runtimes do the same steps, use pivot_root instead of chroot so the old root cannot be reached, and add cgroups, capabilities and seccomp.', root=True)}
<p>Read this box slowly. It is half of Docker in a few lines.</p>
<p>First comes a folder with one single program in it, <code>busybox</code>. It is a penknife with 272 blades: it can be <code>ls</code>, <code>ps</code>, <code>sh</code> and so on, depending on the name by which it is called. That is our &ldquo;image&rdquo;. An image is nothing but a folder with files.</p>
<p>Then the long line. <code>unshare</code> with five curtains, then <code>chroot rootfs</code>, &ldquo;from now on this folder is the root of the tree&rdquo;, and then start the shell in it.</p>
<p>And now look at the answer from inside. The name is <code>box</code>. The two numbers of the namespaces are different from the ones outside: 4026532265 instead of 4026531838. So it is really behind a different curtain. <code>ps</code> shows two processes, and our script is number 1. The network has only <code>lo</code>, and even that is switched off. And the entire disk consists of three entries.</p>
<p>The last command is the test: does the computer outside now have a new name too? <code>hostname | grep -c box</code>. Zero. Outside, nobody has noticed anything.</p>
''', kw=['unshare', 'nsenter', 'lsns', '/proc/PID/ns', 'chroot', 'pivot_root', 'busybox', 'root file system', 'rootfs', 'mount-proc', 'container by hand', 'docker inspect State.Pid'])

K.lesson('layers', 'Images and overlayfs', f'''
<h3>Tracing paper</h3>
<p>An architect draws a ground plan. On top of it she puts a sheet of tracing paper and draws the electricity on it. Then another for the water. If you look from above, you see one complete plan. If something changes with the water, only this one sheet has to be drawn again. And if ten clients are building the same house with different kitchens, ten thin sheets are enough, and the ground plan is needed once.</p>
<p>Container images are built in precisely this way. At the bottom a small Ubuntu, above it Python, above that your program. Each layer contains only what is different from the one below. If you start twenty containers from it, all twenty lie on the same ground plan, and each one gets just a thin, empty sheet at the very top on which it may draw.</p>
<p>This looking from above is called overlayfs, and you can do it by hand.</p>
{run('Join two folders with overlayfs, change, delete and add files', """cd "$(mktemp -d)"
mkdir lower upper work merged
echo base > lower/a.txt
echo keep > lower/b.txt
mount -t overlay overlay -o lowerdir=lower,upperdir=upper,workdir=work merged
echo changed > merged/a.txt
rm merged/b.txt
echo new > merged/c.txt
ls merged
cat lower/a.txt
ls -l upper
umount merged""", note='merged shows the joined view. Changing a.txt copies it up into upper first (copy up), so the lower layer still says base. Deleting b.txt cannot touch the read-only lower layer, so overlayfs puts a <b>whiteout</b> in upper: a character device with the numbers 0, 0, which hides the lower file. The new c.txt exists only in upper. Docker’s overlay2 driver keeps image layers as lower folders and each container’s changes as its upper folder, which is why docker diff can list them.', root=True)}
<p><code>lower</code> is the ground plan, <code>upper</code> the tracing paper, <code>merged</code> the view from above. Three things happen, and each is handled differently.</p>
<p>Changing. <code>a.txt</code> is copied up first and altered up there. Underneath it still says &ldquo;base&rdquo;. The ground plan is never touched.</p>
<p>Deleting. This is the clever one. How do you delete something on a sheet that you are not allowed to touch? You stick a small white label over it on your own sheet. That is the strange entry with the <code>c</code> and <code>0, 0</code>. It is called a whiteout. From above nothing can be seen. Underneath it is still there.</p>
<p>Adding. Simply draw it on top.</p>
{table(['Image practice', 'Why'], [
    ['put rarely changing steps first in the Dockerfile', 'layers are cached and shared, so a change rebuilds only the layers after it'],
    ['delete temporary files in the same RUN step', 'a file deleted in a later layer still takes space in the earlier one, hidden by a whiteout'],
    ['use small base images (alpine, distroless, ubuntu minimal)', 'fewer files to download and fewer packages with security holes'],
    ['keep data in volumes, not in the writable layer', 'the writable layer disappears with the container']])}
<p>From the white label follows the second line of this table, and it regularly costs people gigabytes. You install something in one step and tidy up in the next. The image does not become smaller. The files are lying in the layer below, only with a label over them. And worse: if you copied a password into a layer and deleted it in the next, it is still in there, for everybody who takes the sheets apart.</p>
<p>And from the empty sheet at the top follows the last line. When the container is thrown away, its sheet goes too. Everything that a program writes to &ldquo;its disk&rdquo; is gone then. So data belongs outside, in a volume.</p>
''', kw=['container image', 'image layers', 'overlayfs', 'overlay2', 'lowerdir', 'upperdir', 'workdir', 'copy up', 'whiteout', 'writable layer', 'Dockerfile layers', 'layer cache', 'docker diff', 'volume'])

K.lesson('cgroups', 'cgroups: limits for CPU, memory and processes', f'''
<h3>Every flat has its own fuse</h3>
<p>In a block of flats every flat has a fuse of its own. If somebody switches on the oven, the washing machine and three heaters at the same time, the fuse blows for them. Annoying for them, but in the rest of the house the light stays on.</p>
<p>Curtains alone do not help here. Somebody who sees nobody else can still use up all the electricity. For this there are control groups, cgroups. They count, and they limit: processor time, memory, number of processes, disk.</p>
{shape('cgroup v2 on Ubuntu 24.04', """/sys/fs/cgroup/                    one tree, all controllers
├── system.slice/                  services
│   ├── ssh.service/
│   └── docker-4f2c….scope/        a container
│       ├── cgroup.procs           PIDs in this group
│       ├── memory.max             hard memory limit
│       ├── memory.current         memory in use now
│       ├── cpu.max                "50000 100000" = half a CPU
│       ├── pids.max               the most processes
│       └── memory.events          oom_kill counter
└── user.slice/                    login sessions""", note='Every process belongs to exactly one cgroup, shown in /proc/PID/cgroup as 0::/path. systemd makes a cgroup per service, per login session and per container scope. cgroup v1, still found on older systems and in some containers, has one tree per controller (/sys/fs/cgroup/memory, /sys/fs/cgroup/pids) with other file names.')}
<p>And once again it is folders and files. If you make a folder in <code>/sys/fs/cgroup</code>, you have created a group. If you write a process number into <code>cgroup.procs</code>, that process belongs to it. If you write a number into <code>memory.max</code>, there is the limit. You do not need any special tool. <code>echo</code> is enough.</p>
<p>What is in this picture for your services is already there, by the way. systemd puts every service in one of these folders. That is the yellow cap from the chapter on services.</p>
{run('Stop a runaway with a pids limit of 5', """mkdir /sys/fs/cgroup/pids/demo
echo 5 > /sys/fs/cgroup/pids/demo/pids.max
bash -c 'echo $$ > /sys/fs/cgroup/pids/demo/cgroup.procs
for i in 1 2 3 4 5 6; do sleep 2 & done
wait' 2>&1 | sort | uniq -c
cat /sys/fs/cgroup/pids/demo/pids.max
sleep 2
rmdir /sys/fs/cgroup/pids/demo""", note='The bash and its first four sleeps fill the limit of 5. Every further fork fails with “Resource temporarily unavailable” (EAGAIN), bash retries, and the last sleeps start only when earlier ones end. A fork bomb inside such a group cannot take the machine down. This build container has the older v1 layout, so the folder is /sys/fs/cgroup/pids. On Ubuntu 24.04 the same file pids.max sits in the group’s folder in the one v2 tree.', root=True)}
<p>Five are allowed: the bash itself and four sleeps. The fifth sleep is refused: &ldquo;Resource temporarily unavailable&rdquo;. Bash waits and tries again until one has ended. This small limit is a protection against a program that makes copies of itself, which make copies of themselves. Without a fence such a thing brings the largest computer to its knees within seconds. With one, nobody else notices anything.</p>
<p>The box uses the older layout with a separate tree for each kind, <code>pids/</code>, <code>memory/</code>. On Ubuntu 24.04 and later there is a single tree, as in the picture above, and from systemd 259 on the old one no longer works at all. The idea is the same, and even the file is called <code>pids.max</code> in both.</p>
<p>One thing about these limits surprises many people: a program inside does not necessarily know about them. It asks how many processors the computer has, and the answer is 64, although its fence allows it one. So it starts 64 workers, and they stand on each other&rsquo;s feet. With memory it is the same. Newer versions of Java, Go and Node.js look into the cgroup and adapt to it. With an older one you have to tell it yourself.</p>
{cmdtable([
    ('systemd-cgls', 'The cgroup tree with the processes in it', 'systemd-cgls -u ssh.service'),
    ('systemd-cgtop', 'CPU, memory and I/O per cgroup, like top', 'systemd-cgtop -m'),
    ('systemd-run --scope -p MemoryMax=500M -p CPUQuota=50% CMD', 'Run one command in its own limited cgroup', 'sudo systemd-run --scope -p MemoryMax=500M ./import.sh'),
    ('systemctl set-property UNIT KEY=VAL', 'Change limits of a running service (and keep them)', 'sudo systemctl set-property nginx.service CPUQuota=200%'),
    ('docker run --memory 512m --cpus 1.5 --pids-limit 100', 'The same limits for one container', 'docker run --memory 512m --cpus 1.5 nginx')])}
<p>If you ever wonder what <code>docker run --memory 512m</code> does: it writes a number into a file. That is all.</p>
''', kw=['cgroups', 'cgroup v2', 'cgroup v1', 'control groups', '/sys/fs/cgroup', 'cgroup.procs', 'memory.max', 'memory.current', 'cpu.max', 'pids.max', 'memory.events', '/proc/PID/cgroup', 'systemd slice', 'systemd-cgls', 'systemd-cgtop', 'systemd-run --scope', 'CPUQuota', 'set-property', 'fork bomb', 'Resource temporarily unavailable', 'docker --memory', 'docker --cpus', '--pids-limit'])

K.lesson('caps', 'Capabilities, seccomp and rootless containers', f'''
<h3>Instead of the master key, one single key</h3>
<p>In a large house the caretaker has the master key. Now the florist is supposed to water the plants in the hall on the third floor. Do you give them the master key? You give them the key to the hall.</p>
<p>For a long time Linux knew only the master key: root or not root. A web server that wanted port 80 had to be root, and with that it was also allowed to delete the disk, to read every letter and to load kernel modules. Today the power of root is taken apart into about 40 pieces, the capabilities. You can hand them out one at a time.</p>
{run('Give one program one capability instead of root', """getcap /usr/bin/ping
capsh --decode=0000000000000400
ip netns add lab
ip -n lab link set lo up
cp /usr/bin/python3.12 /usr/local/bin/pyweb
ip netns exec lab sudo -u learner python3 -c 'import socket; socket.socket().bind(("127.0.0.1", 80))' 2>&1 | tail -n 1
setcap cap_net_bind_service=+ep /usr/local/bin/pyweb
getcap /usr/local/bin/pyweb
ip netns exec lab sudo -u learner /usr/local/bin/pyweb -c 'import socket; socket.socket().bind(("127.0.0.1", 80)); print("bound to port 80")'
sudo -u learner grep CapEff /proc/self/status
rm /usr/local/bin/pyweb
ip netns delete lab""", note='ping on Ubuntu 24.04 carries cap_net_raw instead of being SUID root. capsh --decode turns a hex mask into names. As learner, Python may not bind port 80 (PermissionError), but a copy of the Python program with the file capability cap_net_bind_service may, with no other root power. (The test runs in a network namespace so it touches no real port 80.) A normal user’s effective set is all zeros. A root shell on a normal host shows 000001ffffffffff, all 41 bits set, while a container usually gets a much smaller set because the runtime drops the dangerous ones.', root=True)}
<p><code>learner</code> may not use port 80. &ldquo;Permission denied.&rdquo; Then the program receives one single key, <code>cap_net_bind_service</code>, and nothing else. The same user, the same program, and it works. If somebody breaks into it, they can occupy port 80. They cannot read <code>/etc/shadow</code>, they cannot format anything, they cannot even change the clock.</p>
<p>At the beginning of the box it says that <code>ping</code> works like this too. In former times it was a program with the <code>s</code> bit that ran as root. Today it carries one single key. That is one burglar&rsquo;s entrance fewer on every computer in the world.</p>
<p>Beside the keys there is a second fence, seccomp. You know that a program can only do something by handing in a slip at the counter. seccomp is a list at the counter: this process may hand in these slips, and those not at all, no matter how politely it asks. A web server never has to load a new kernel. So why should the slip for it even be accepted. Docker comes with such a list ready-made, and in all probability you have never noticed it. That is the best thing that can be said about a safety measure.</p>
{table(['Option', 'Effect'], [
    ['<code>--cap-drop ALL --cap-add NET_BIND_SERVICE</code>', 'start from no capabilities and add only what is needed'],
    ['<code>--security-opt no-new-privileges</code>', 'SUID programs and file capabilities cannot raise privileges inside'],
    ['<code>--read-only</code>', 'the container’s root file system cannot be changed'],
    ['<code>--user 1000:1000</code>', 'run the process as a normal user, not root'],
    ['the default seccomp profile', 'Docker and Podman block about 40 to 50 risky system calls, such as kexec_load and add_key'],
    ['<code>--privileged</code>', 'turns all of this off: avoid it'],
    ['rootless Podman or Docker', 'a user namespace maps root inside to your own user outside, using /etc/subuid and /etc/subgid']])}
<p>In a container you may be root, and yet you are not the same root. Most of the keys have been taken off the ring. If you want to be more careful, take all of them off and hand back the one that is really needed. That is the first line, and it is less work than it sounds. Most programs do not need a single one.</p>
<p>And please be wary of the last line but one. <code>--privileged</code> can be found in countless instructions on the internet, because then &ldquo;it works at last&rdquo;. Of course it works. You have opened all the curtains, taken out the fuses and handed over the master key. What is left is a process as root on your computer.</p>
{steps('Who does what when you type docker run nginx', [
    'The <b>docker</b> client sends the request to the <b>dockerd</b> daemon over /run/docker.sock (anyone who can write that socket is effectively root).',
    'dockerd asks <b>containerd</b> to pull the image layers and prepare an overlayfs snapshot.',
    'containerd starts a shim, which calls <b>runc</b> with an OCI bundle: a config.json with namespaces, cgroups, capabilities, seccomp, mounts, plus the root file system.',
    'runc makes the namespaces and cgroup, switches root with pivot_root, drops capabilities, loads seccomp and finally runs execve on nginx, which becomes PID 1 of the container. runc then exits.',
    'Podman does the same without a daemon, and Kubernetes talks to containerd or CRI-O through the CRI interface.'])}
<p>Here you see that Docker itself does surprisingly little. It fetches layers, writes a plan, and in the end a small program called <code>runc</code> does exactly what you did by hand in the second lesson. After that <code>runc</code> disappears. What remains is a process.</p>
''', kw=['capabilities', 'CAP_NET_BIND_SERVICE', 'CAP_NET_RAW', 'CAP_SYS_ADMIN', 'file capabilities', 'getcap', 'setcap', 'capsh', 'CapEff', 'cap-drop', 'cap-add', 'no-new-privileges', 'read-only container', 'seccomp profile', 'privileged container', 'rootless', 'Podman', 'subuid', 'subgid', 'dockerd', 'containerd', 'runc', 'OCI', 'CRI-O', 'docker.sock'])

K.lesson('practice', 'Practice: namespaces, cgroups and capabilities', f'''
<h3>Your turn</h3>
<p>You look behind the curtains on the practice server: which namespaces does your shell have, in which cgroup is it, and which keys does it carry. Read the numbers in the square brackets. If two processes have the same number, they are behind the same curtain.</p>
{lab('Container building blocks', [
    ('List the namespace links of your shell.', 'ls -l /proc/$$/ns', [{'out': r'uts -> uts:\['}]),
    ('Show the network namespace of your shell with readlink.', 'readlink /proc/$$/ns/net', [{'out': r'^net:\[\d+\]$'}]),
    ('Show which cgroup your shell is in.', 'cat /proc/$$/cgroup', [{'out': r'^0::/user\.slice/'}]),
    ('Show the cgroup of sshd, PID 412.', 'cat /proc/412/cgroup', [{'out': 'system.slice/ssh.service'}]),
    ('Show the effective capabilities of a normal process.', 'grep CapEff /proc/self/status', [{'out': r'CapEff:\s+0000000000000000'}]),
    ('Show them for a root process.', 'sudo grep CapEff /proc/self/status', [{'out': r'CapEff:\s+000001ffffffffff'}]),
    ('Decode the mask 0000000000000400.', 'capsh --decode=0000000000000400', [{'out': 'cap_net_bind_service'}]),
    ('Show the file capabilities of ping.', 'getcap /usr/bin/ping', [{'out': 'cap_net_raw=ep'}]),
    ('Copy cat to /usr/local/bin/webcat with sudo.', 'sudo cp /usr/bin/cat /usr/local/bin/webcat', [{'exists': '/usr/local/bin/webcat'}]),
    ('Give webcat the capability cap_net_bind_service=+ep.', 'sudo setcap cap_net_bind_service=+ep /usr/local/bin/webcat', [{'cmd': r'setcap\s+cap_net_bind_service'}]),
    ('Check it with getcap.', 'getcap /usr/local/bin/webcat', [{'out': 'cap_net_bind_service=ep'}])])}
''', kw=['namespace lab', 'cgroup lab', 'capability lab', 'getcap practice', 'setcap practice'])

K.lesson('levels', 'Containers from school to research', f'''
<h3>When the wall is too thin</h3>
<p>Sometimes a shared heating is not good enough. A company that runs programs of strangers, from thousands of customers who do not know each other, does not want to rely on there being no hole in the kernel. For this there are things in between. With gVisor a kernel of its own sits in front, written in a safer language, and takes the slips at the counter. With Firecracker and Kata every container gets a tiny virtual machine of its own that starts in an eighth of a second. The operators of large clouds use this for their functions.</p>
<p>For your own programs on your own server ordinary containers are the right choice. But the question remains the same as with every wall: what is behind it if it falls?</p>
{ladder(
    '<p>A container is a program packed with everything it needs, which runs in its own little room on the computer: it sees only its own files, its own network and its own processes, while sharing the computer’s kernel.</p>',
    '<p>Explain namespaces, cgroups, capabilities, seccomp and overlayfs, read /proc/PID/ns and cgroup, use unshare and nsenter to debug, set limits for containers and services, drop capabilities, run as a normal user, and avoid --privileged and a writable docker.sock.</p>',
    '<p>Platform teams run Kubernetes with resource requests and limits, Pod Security Standards, network policies, rootless and read-only containers, image scanning and signing (Trivy, cosign, SBOMs), and stronger isolation where needed with gVisor (a user space kernel), Kata Containers or Firecracker micro VMs.</p>',
    '<p>Research studies container escapes and kernel attack surface, eBPF based security and observability (Cilium, Falco, Tetragon), WebAssembly as a lighter sandbox, confidential containers in encrypted VMs (AMD SEV, Intel TDX), and the cost of isolation for serverless platforms that start thousands of sandboxes per second.</p>')}
{scene('the container that could read the host', '<p>A team ran a monitoring container with --privileged and the host’s / mounted inside, because “it needed access”. A bug in the tool let an attacker run commands, and with all capabilities and the host files they read SSH keys from the host. In the clean-up, the team listed what the tool really needed: read access to /proc and one capability (CAP_SYS_PTRACE). They ran it with --cap-drop ALL --cap-add SYS_PTRACE, a read-only root file system and no host mounts, and added a policy that rejects privileged containers.</p>')}
<h3>Why it became so popular</h3>
<p>The individual parts are old. Namespaces have existed since 2002, cgroups since 2008. Docker came in 2013 and invented none of it. What it invented was the packaging. Until then &ldquo;it works on my computer&rdquo; was a standing joke. On the laptop there was a different version of a library from the one on the server, and nobody knew it.</p>
<p>With an image one packs the whole room, with wallpaper and furniture, and sends it off. What ran here runs there, since it is the same room. It is like with the steel boxes on ships. There had always been ships and always goods. Only when all the boxes had the same size did loading stop being a matter of days.</p>
<h3>A second example: the exhibition with the four screens</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small museum association in the region of Bamberg is putting on an exhibition with four interactive screens. Behind them is one computer with four containers, one for each screen, programmed by four student groups. Two days before the opening the third screen, a quiz, brings everything to a standstill. After about twenty minutes all four are frozen.</p>
<p>Korbinian is responsible for the technical side. He does not know the programs and does not have time to read them. He looks at the walls between them. <code>docker stats</code> shows: quiz, memory 6.1 of 7.7 gigabytes, and climbing. The four have curtains but no fuses. Nobody had thought of it, since Docker sets no limits by itself.</p>
<p>He gives each one 1 gigabyte and one and a half processors, <code>--memory 1g --cpus 1.5 --pids-limit 200</code>, and <code>--restart unless-stopped</code>. After twenty minutes the quiz dies, status 137. The other three do not notice. After three seconds the quiz is there again.</p>
<p>Now there is time to look for the actual fault, and he finds a second thing. Inside, the quiz writes a picture of every player to <code>/data</code>. Since the restart all of them are gone. They were on the uppermost sheet. He sets up a volume, <code>-v quiz-data:/data</code>.</p>
<p>On the evening before the opening he goes through the four start commands once more. In the second group&rsquo;s it says <code>--privileged</code>. &ldquo;Without it the sound didn&rsquo;t work,&rdquo; they say. It turns out that one single device was missing: <code>--device /dev/snd</code>. One key instead of all of them.</p>
<p>The exhibition runs for eleven weeks. The quiz restarted 31 times in that period, according to the log. None of the visitors ever mentioned it.</p>
<h3>A wrong belief: what runs in a container cannot do any harm</h3>
<p>A container is a very good way of keeping things apart. It is not automatically a prison. As it is started by default, the program inside often runs as root, and root in the container is, seen from the kernel, the same user number 0 as outside, only with fewer keys. If you then also hand in the folder <code>/</code> or the Docker socket, nothing remains of the wall. Three habits cost nothing and change a great deal: an ordinary user inside, no <code>--privileged</code>, and nothing from the host that is not needed. Or you use rootless containers from the start, in which root inside is only you outside.</p>
<h3>What you should take with you</h3>
<ul><li>A container is a process. Namespaces decide what it sees, cgroups what it uses, capabilities what it may do.</li><li>It shares the kernel with everybody. A virtual machine has its own.</li><li>Images are layers on top of each other. What is deleted in a later one is still in the earlier one.</li><li>What the container writes on its own sheet disappears with it. Data belongs in volumes.</li><li>Always set limits: memory, processors, number of processes.</li><li>One key instead of the master key. Never <code>--privileged</code> because &ldquo;it works then&rdquo;.</li></ul>
<p>Something for today: type <code>ls -l /proc/$$/ns</code> and then <code>sudo ls -l /proc/1/ns</code>. Compare the numbers in the brackets. They are the same: you and number 1 are behind the same curtain. If you have Docker, start a container and compare its numbers with yours. In this moment you see what a container is. It is eight numbers that are different.</p>
''', kw=['Kubernetes', 'resource limits', 'Pod Security Standards', 'NetworkPolicy', 'image scanning', 'Trivy', 'cosign', 'SBOM', 'gVisor', 'Kata Containers', 'Firecracker', 'container escape', 'Falco', 'Tetragon', 'WebAssembly sandbox', 'confidential containers'])

K.quiz('e', 'What does a container share with its host?', ['Nothing', 'The kernel', 'Its root file system', 'Its process ids'], 1, 'One kernel.', 'Virtual machines have their own.')
K.quiz('e', 'Which kernel feature gives a container its own process ids?', ['cgroups', 'the PID namespace', 'seccomp', 'overlayfs'], 1, 'Namespaces isolate views.', 'The first process inside is PID 1.')
K.quiz('e', 'Which feature limits how much memory a container may use?', ['namespaces', 'cgroups', 'chroot', 'capabilities'], 1, 'Control groups.', 'memory.max.')
K.quiz('e', 'Which command runs a program in new namespaces?', ['nsenter', 'unshare', 'chroot', 'lsns'], 1, 'Un-share.', 'nsenter joins existing ones.')
K.quiz('m', 'Where can you see the namespaces of a process?', ['/etc/namespaces', '/proc/PID/ns', '/sys/ns', 'lsblk'], 1, 'Links in /proc.', 'Equal inode numbers mean the same namespace.')
K.quiz('m', 'What does overlayfs put in the upper layer when you delete a file of a lower layer?', ['Nothing', 'A whiteout (a 0, 0 character device)', 'A copy of the file', 'A symbolic link'], 1, 'Hide, not delete.', 'The lower layer is read only.')
K.quiz('m', 'Why does a file deleted in a later Dockerfile step still make the image bigger?', ['A Docker bug', 'The earlier layer still contains it, the later one only hides it', 'Compression', 'The cache'], 1, 'Layers.', 'Clean up in the same RUN step.')
K.quiz('m', 'What does CAP_NET_BIND_SERVICE allow?', ['Raw sockets', 'Binding to ports below 1024', 'Changing the firewall', 'Mounting'], 1, 'Low ports.', 'Without full root.')
K.quiz('m', 'A container with pids.max 100 tries to start process 101. What happens?', ['The host crashes', 'fork fails with Resource temporarily unavailable', 'The oldest process is killed', 'Nothing'], 1, 'EAGAIN.', 'Fork bombs stay contained.')
K.quiz('h', 'Which program finally creates the namespaces and starts the container process for Docker?', ['dockerd', 'runc', 'the docker client', 'systemd'], 1, 'The OCI runtime.', 'Called through containerd and a shim.')
K.quiz('h', 'Why is write access to /run/docker.sock as good as root?', ['It is not', 'You can start a privileged container with the host’s / mounted', 'It holds passwords', 'It runs as root by itself'], 1, 'The daemon obeys.', 'Treat the docker group like sudo.')
K.quiz('h', 'What does a user namespace give rootless containers?', ['More speed', 'Root inside maps to an unprivileged user outside', 'A new kernel', 'No network'], 1, 'Mapped ids.', '/etc/subuid and subgid.')
K.quiz('h', 'How do you run the host’s ss inside a container’s network namespace?', ['docker exec ss', 'nsenter -t PID --net ss -tln', 'chroot', 'unshare --net'], 1, 'Join, do not create.', 'PID from docker inspect.')
K.quiz('x', 'Why do some platforms use gVisor or Firecracker instead of plain containers?', ['Speed only', 'They do not share the host kernel directly, which reduces the kernel attack surface', 'They need no images', 'They are older'], 1, 'Stronger isolation.', 'For untrusted code.')

K.calc('e', 'cpu.max is "50000 100000". What share of one CPU may the group use, in percent?', '50', 'Quota over period.', ['50000 ÷ 100000 = 0.5.', '× 100.', eq('50 %')], check=50)
K.calc('e', 'A host runs 12 containers with a 512 MiB memory limit each. How many MiB could they use together at most?', '6144', 'Multiply.', ['12 × 512.', 'Limits, not current use.', eq('6144 MiB')], check=6144)
K.calc('m', 'cpu.max "150000 100000" allows how many CPUs worth of time?', '1.5', 'Quota over period.', ['150000 ÷ 100000.', 'More than 1 means several CPUs.', eq('1.5 CPUs')], check=1.5)
K.calc('m', 'The capability mask 0x400 has which bit set? (count from 0)', '10', 'Powers of 2.', ['0x400 = 1024.', '1024 = 2 to the power 10.', eq('bit 10, CAP_NET_BIND_SERVICE')], check=10)
K.calc('h', 'An image has layers of 80, 120 and 15 MB. Five containers run from it and each writes 4 MB. How many MB of disk do they use together?', '235', 'Layers are shared.', ['Image layers once: 80 + 120 + 15 = 215.', 'Writable layers: 5 × 4 = 20.', eq('215 + 20 = 235 MB')], check=235)
K.calc('h', 'A fork bomb doubles its processes every second, starting at 1. pids.max is 512. After how many seconds does it hit the limit?', '9', 'Powers of 2.', ['2 to the power 9 = 512.', 'After 9 doublings.', eq('9 s')], check=9)
K.calc('x', 'A full capability mask covers capabilities 0 to 40. How many capabilities is that?', '41', 'Count both ends.', ['0 to 40 inclusive.', '40 − 0 + 1.', eq('41 capabilities')], check=41)

K.must('What a container is', 'A process with namespaces, a root file system, cgroup limits, fewer capabilities and a seccomp filter, sharing the host kernel.')
K.must('Namespaces', 'mnt, uts, ipc, pid, net, user, cgroup, time. /proc/PID/ns links, unshare to create, nsenter to join, lsns to list.')
K.must('Images', 'Read-only layers joined by overlayfs with a writable upper layer. Copy up on change, whiteouts for deletes.')
K.must('cgroups', 'One v2 tree in /sys/fs/cgroup on Ubuntu 24.04, memory.max, cpu.max, pids.max, /proc/PID/cgroup, systemd-cgls, systemd-cgtop, systemd-run -p.')
K.must('Least privilege', 'Capabilities (getcap, setcap, capsh --decode), --cap-drop ALL, no-new-privileges, non-root user, rootless with user namespaces, never --privileged. Docker: dockerd, containerd, runc.')

T = K.topic(
    slug='containers-inside', topic='containers-inside',
    step=(3, 'Containers and performance', 'lx-adv-3', 'Build a container from kernel features by hand, then find out why a system is slow with the right tools and method, and finish with a full revision of the course.', 'Expert'),
    title='Containers under the hood: namespaces, cgroups, layers and capabilities', short='Containers inside', badge='3.1', minutes=60, added='2026-11-24',
    lead='See that a container is just a process: build one by hand with unshare and chroot, join image layers with overlayfs, limit it with cgroups, and take away root’s powers with capabilities, seccomp and user namespaces.',
    desc='Containers as processes, the eight namespaces, /proc/PID/ns, unshare and nsenter, a busybox container by hand, overlayfs layers and whiteouts, cgroups v2 and a real pids limit, systemd slices and limits, capabilities with getcap, setcap and capsh, seccomp, rootless containers, and how docker, containerd and runc work together.',
    summary='Namespaces, a container by hand, overlayfs, cgroups, capabilities, seccomp, runc.',
    keywords=['container', 'namespaces', 'unshare', 'nsenter', 'chroot', 'overlayfs', 'cgroups', 'cgroup v2', 'capabilities', 'setcap', 'seccomp', 'rootless', 'Docker', 'Podman', 'runc', 'containerd'],
    recap='<p>A container is a normal process that namespaces give its own view, an image gives its own files through overlayfs layers, cgroups limit, and dropped capabilities and seccomp restrict. unshare and chroot build one by hand, nsenter joins one, and runc does the same steps for Docker, Podman and Kubernetes. All containers share the host kernel.</p>')
