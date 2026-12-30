# System administration 3.2: LVM, RAID, swap and backups. LVM physical volumes, volume groups, logical volumes and
# 4 MiB extents (pvcreate, vgcreate, vgextend, lvcreate, lvextend -r, pvs, vgs, lvs, pvmove, snapshots), software RAID
# with mdadm and /proc/mdstat (levels 0, 1, 5, 6, 10, replacing a failed disk), swap partitions and swap files
# (mkswap, swapon, swapoff, fstab, vm.swappiness), and backups (3-2-1 rule, tar full and incremental archives with
# --listed-incremental, rsync -a --delete --dry-run, --link-dest snapshots, restore tests, restic and borg).
# Sources: lvm(8), pvcreate(8), vgcreate(8), lvcreate(8), lvextend(8), lvmthin(7), lvs(8), mdadm(8), md(4),
# mkswap(8), swapon(8), fallocate(1), proc(5) for /proc/sys/vm/swappiness, the kernel admin guide on sysctl/vm,
# tar(1) and the GNU tar manual on incremental dumps, rsync(1), restic and BorgBackup documentation, and real runs
# on loop devices in the build container (lvcreate and mdadm need kernel modules the container lacks, so their output
# comes from the practice shell or is marked as typical).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('lvm', 'LVM: storage pools made of disks', f'''
<h3>The kitchen with movable walls</h3>
<p>A family moves into a flat with fixed walls. The kitchen is too small, the storeroom beside it is half empty. Everybody can see that a metre less there would be a metre more here. But the wall is made of brick, and so for ten years they step on each other&rsquo;s feet when they cook.</p>
<p>In the flat next door there are walls that can be moved. When a child is born, the study shrinks. When it moves out, the living room grows. The area as a whole has remained the same. It is only divided up differently.</p>
<p>Ordinary partitions are brick walls. When you set up a server, you have to guess how much space the database will need in three years, and you will guess wrongly. LVM, the Logical Volume Manager, gives you movable walls. It puts one layer between the disks and the file systems, and everything that is good about it comes from this layer.</p>
{table(['Layer', 'What it is', 'Made with', 'Listed with'], [
    ['Physical volume (PV)', 'a disk or partition with an LVM label, cut into extents of 4 MiB', '<code>pvcreate /dev/sdc</code>', '<code>pvs</code>, <code>pvdisplay</code>'],
    ['Volume group (VG)', 'a pool of extents from one or more PVs', '<code>vgcreate vgdata /dev/sdc</code>', '<code>vgs</code>, <code>vgdisplay</code>'],
    ['Logical volume (LV)', 'a block device cut from the pool, used like a partition', '<code>lvcreate -n web -L 10G vgdata</code>', '<code>lvs</code>, <code>lvdisplay</code>']])}
<p>Three words, and it is best to learn them from bottom to top. Disks are thrown into the pool: those are the physical volumes, PV. The pool itself is the volume group, VG. And from the pool you cut pieces of any size: the logical volumes, LV. You put a file system on such a piece, as you would with a partition.</p>
<p>In between there is a little trick. Every disk is cut into small cubes of 4 MiB, called extents. A volume is nothing but a list of cubes. Where they lie does not matter to it. Half can be on one disk and half on the other. To make a volume larger, a few cubes are added to the list. Nothing has to be moved. That is why it is done in a second, even with a terabyte.</p>
{play('lx-lvm')}
<p>Choose a size for the web volume in the animation, then make it larger than the first disk. Watch how cubes from the second disk are simply taken in addition. The file system above does not notice anything of this. For it there is one long row of blocks, without a gap and without a seam.</p>
{run('Physical volumes and a volume group on two loop devices', """cd "$(mktemp -d)"
truncate -s 1G d1.img d2.img
a=$(losetup -f --show d1.img)
b=$(losetup -f --show d2.img)
pvcreate "$a" "$b"
vgcreate vgdata "$a" "$b"
pvs
vgs
vgdisplay vgdata | grep -E 'VG Size|PE Size|Total PE|Free  PE'
vgremove -q vgdata
pvremove -q "$a" "$b"
losetup -d "$a" "$b\"""", note='Each 1 GiB PV gives 1020 MiB, because LVM keeps 1 MiB for its own metadata and counts only whole 4 MiB extents. The pool holds 510 extents. The Attr column a-- means the PV is allocatable. Creating logical volumes needs the device-mapper driver of the kernel, which this build container lacks, so the next box comes from the practice shell.', root=True)}
<p>Two disks with 1 GiB each went in, and the pool holds 1.99. A tiny bit is missing, since every disk gets a label at the front, and only whole cubes are counted. 255 cubes per disk, 510 altogether, times 4 MiB makes 2,040 MiB.</p>
{sample('Cut a logical volume from the pool, format it and mount it', """sudo lvcreate -n web -L 12G vgdata
sudo lvs
sudo mkfs.ext4 -q -L web /dev/vgdata/web
sudo mkdir /srv/web
sudo mount /dev/vgdata/web /srv/web
df -h /srv/web
lsblk /dev/sdc""", out=['  Logical volume "web" created.', """  LV  VG     Attr       LSize  Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  web vgdata -wi-a----- 12.00g""", '', '', '', """Filesystem             Size Used Avail Use% Mounted on
/dev/mapper/vgdata-web  12G  24K   12G   1% /srv/web""", """NAME         MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
sdc           8:32  0   20G  0 disk
└─vgdata-web 253:0  0   12G  0 lvm  /srv/web"""], note='The same volume has three names: /dev/vgdata/web and /dev/mapper/vgdata-web are links to the device-mapper device /dev/dm-0, which has the major number 253. In the Attr column, w means writable, i means inherited allocation, a means active, and an o appears once the volume is open, for example mounted.')}
<p>From the pool 12 of 20 GiB are cut out here. The remaining 8 are not wasted. They are lying in reserve, and this is the most important habit with LVM: do not hand out everything at once. Making something larger is easy at any time. Making it smaller is laborious, with xfs it is even impossible. So give each volume what it needs today, and leave the rest in the pool.</p>
''', kw=['LVM', 'logical volume manager', 'physical volume', 'PV', 'volume group', 'VG', 'logical volume', 'LV', 'extent', 'PE size', 'pvcreate', 'vgcreate', 'lvcreate', 'pvs', 'vgs', 'lvs', '/dev/mapper', 'device-mapper'])

K.lesson('lvmgrow', 'Growing, moving and snapshotting volumes', f'''
<h3>Growing while the guests are eating</h3>
{cmdtable([
    ('lvextend -r -L +5G LV', 'Grow by 5 GiB and grow the file system too (-r)', 'sudo lvextend -r -L +5G /dev/vgdata/web'),
    ('lvextend -r -l +100%FREE LV', 'Grow into all free space of the pool', 'sudo lvextend -r -l +100%FREE /dev/vgdata/web'),
    ('vgextend VG PV', 'Add a new disk to the pool', 'sudo vgextend vgdata /dev/sdd'),
    ('pvmove PV', 'Move all extents off a disk, online', 'sudo pvmove /dev/sdc'),
    ('vgreduce VG PV', 'Take an empty disk out of the pool', 'sudo vgreduce vgdata /dev/sdc'),
    ('lvcreate -s -L 2G -n NAME LV', 'A snapshot: a frozen view of a volume', 'sudo lvcreate -s -L 2G -n web-snap vgdata/web'),
    ('lvremove VG/LV', 'Delete a volume (unmount it first)', 'sudo lvremove vgdata/web-snap')])}
<p>The most frequent of these commands is the first. Learn it together with the <code>-r</code>. You know from the last chapter that there are two things: the land and the house. <code>lvextend</code> makes the land larger. <code>-r</code> says: and the house at the same time, please. Without it you stand there afterwards, <code>lvs</code> says 22 GiB and <code>df</code> says 12, and it takes you a quarter of an hour until you find out why.</p>
{sample('The pool is full, so add a disk and grow the mounted volume', """sudo lvextend -r -L +10G /dev/vgdata/web
sudo vgextend vgdata /dev/sdd
sudo lvextend -r -L +10G /dev/vgdata/web
sudo pvs""", out=['  Insufficient free space: 2560 extents needed, but only 2047 available', """  Physical volume "/dev/sdd" successfully created.
  Volume group "vgdata" successfully extended""", """  Size of logical volume vgdata/web changed from 12.00 GiB (3072 extents) to 22.00 GiB (5632 extents).
  Logical volume vgdata/web successfully resized.
resize2fs 1.47.0 (5-Feb-2023)
Filesystem at /dev/mapper/vgdata-web is mounted on /srv/web; on-line resizing required
old_desc_blocks = 2, new_desc_blocks = 3
The filesystem on /dev/mapper/vgdata-web is now 5767168 (4k) blocks long.""", """  PV       VG     Fmt  Attr PSize   PFree
  /dev/sdc vgdata lvm2 a--  <20.00g    0
  /dev/sdd vgdata lvm2 a--  <10.00g 7.99g"""], note='This comes from the practice shell, whose messages follow lvm2 2.03 and e2fsprogs 1.47 on Ubuntu 24.04. vgextend runs pvcreate for a disk that is not a PV yet. The -r option calls resize2fs (through fsadm) after the volume has grown, and ext4 grows while mounted. Without -r you must run resize2fs, or xfs_growfs for xfs, yourself.')}
<p>Read what happens here as a small story. We want 10 GiB more. LVM says no, and it says so precisely: 2,560 cubes would be needed, there are only 2,047 left. So a second disk is thrown into the pool, <code>vgextend</code>. The same command as before, and now it works. Not a single visitor of the website has noticed anything. The page was running the whole time, and the new disk was put to use in under a minute.</p>
<p>In the last output you see where the cubes are. The first disk is completely occupied, and a good 2 GiB have been taken from the second.</p>
{steps('Replace an old disk without downtime', [
    'Add the new disk to the pool: <code>sudo vgextend vgdata /dev/sde</code>.',
    'Move every extent off the old disk while the volumes stay mounted: <code>sudo pvmove /dev/sdc</code>.',
    'Take the empty disk out of the pool: <code>sudo vgreduce vgdata /dev/sdc</code>.',
    'Remove its LVM label with <code>sudo pvremove /dev/sdc</code>, then take it out of the machine.'])}
<p>These steps also work the other way round. If a disk is getting old, you put a new one into the pool, move all the cubes over with <code>pvmove</code>, and take the old one out. All of it during operation. It is like changing the wheels on a moving train, only that here it really works.</p>
<p>But one thing you have to be clear about. A volume that lies on two disks is broken if one of them breaks. LVM distributes, it does not protect. With two disks in a pool the probability that you will have bad luck has even doubled. For the protection there is something else, and it comes in the next lesson.</p>
{note('A snapshot made with lvcreate -s freezes a volume at one moment, so a backup can copy a consistent state while the original keeps changing. Only changed blocks use space in the snapshot, and a classic snapshot becomes invalid when that space (-L) fills up, so remove it after the backup. Thin pools (lvmthin) allow cheaper snapshots and overcommitted volumes.', 'tip')}
<p>A snapshot freezes the state of a volume. From now on the old content of every block that is changed is put aside first. So you can make a backup of a state in which nothing is moving, although people go on working. But it lies in the same pool, on the same disks. It is an aid and not a backup. And if its space is used up, it becomes invalid without a sound.</p>
''', kw=['lvextend', 'lvextend -r', '100%FREE', 'vgextend', 'pvmove', 'vgreduce', 'pvremove', 'LVM snapshot', 'lvcreate -s', 'thin pool', 'lvmthin', 'online resize', 'grow logical volume'])

K.lesson('raid', 'RAID: surviving a broken disk', f'''
<h3>Two people who both know the way</h3>
<p>If only one person in the group knows the way and falls ill, the hike is over. If two know it, one can fall ill. That costs something, since both have had to learn it. But you arrive.</p>
<p>Disks fall ill. Not perhaps, but certainly, only nobody knows when. RAID puts several disks together in such a way that one of them may fail and the computer goes on running. The word stands for a &ldquo;redundant array of independent disks&rdquo;.</p>
{table(['Level', 'How it works', 'Usable space with n disks of size s', 'Disks that may fail'], [
    ['RAID 0', 'stripes data across the disks for speed', 'n × s', 'none: one failure loses everything'],
    ['RAID 1', 'mirrors: every disk holds the same data', 's', 'all but one'],
    ['RAID 5', 'stripes with one parity block per stripe (at least 3 disks)', '(n − 1) × s', 'one'],
    ['RAID 6', 'stripes with two parity blocks (at least 4 disks)', '(n − 2) × s', 'two'],
    ['RAID 10', 'stripes over mirrored pairs (at least 4 disks)', 'n × s ÷ 2', 'one in each pair']])}
<p>Go through them with one question: what happens when a disk dies?</p>
<p>RAID 0 divides everything up over all the disks. It is fast, and if one goes, everything is gone. The zero stands for what remains then.</p>
<p>RAID 1 writes everything twice. Simple, solid, and half of the space is gone. With two disks this is almost always the right choice.</p>
<p>RAID 5 is cleverer. Suppose you have two numbers, 7 and 5, and you write down their sum as well, 12. If one of the three gets lost, you can work it out from the other two. 12 minus 5 is 7. Exactly so (only with a different kind of arithmetic) parity works: of four disks one is used for the sums. One may fail.</p>
<p>RAID 6 keeps two different sums, so two may fail. RAID 10 makes pairs and distributes over the pairs.</p>
{eq('RAID 5 usable = (n − 1) × s,   RAID 6 usable = (n − 2) × s')}
<p>Let us calculate with four disks of 8 TB each. RAID 5 gives (4 − 1) × 8 = 24 TB. RAID 6 gives (4 − 2) × 8 = 16 TB. RAID 10 gives 4 × 8 ÷ 2 = 16 TB too. So why does anybody take RAID 6 at all, or RAID 5, if RAID 5 has the most?</p>
<p>Because of the hours after the failure. The new disk is in, and now everything has to be calculated anew, and for this all the other disks are read from the first to the last byte. With large disks this takes a day or longer. They are all just as old as the dead one, they come from the same box, and now of all times they have to work as hard as never before. If a second one dies in these hours, with RAID 5 everything is lost. That is why large disks are no longer put into a RAID 5.</p>
{sample('Build a mirror and read its state (typical output, the build container has no md driver)', """sudo mdadm --create /dev/md0 --level=1 --raid-devices=2 /dev/sdc1 /dev/sdd1
cat /proc/mdstat""", out=["""mdadm: Note: this array has metadata at the start and
    may not be suitable as a boot device.  If you plan to
    store '/boot' on this device please ensure that
    your boot-loader understands md/v1.x metadata, or use
    --metadata=0.90
Continue creating array? y
mdadm: Defaulting to version 1.2 metadata
mdadm: array /dev/md0 started.""", """Personalities : [raid1]
md0 : active raid1 sdd1[1] sdc1[0]
      10476544 blocks super 1.2 [2/2] [UU]
      [=====>...............]  resync = 28.5% (2987776/10476544) finish=1.2min speed=103027K/sec

unused devices: <none>"""], note='The mdadm messages up to the question were printed by mdadm 4.3 in the build container before it stopped for lack of the md kernel module. [2/2] [UU] means two of two disks are up. A degraded mirror shows [2/1] [U_], and a failed member is marked (F). The first resync copies one disk onto the other in the background, and the array can be used meanwhile.')}
<p>The part in the square brackets is what you want to be able to read. <code>[2/2] [UU]</code>: two of two are there, both are &ldquo;up&rdquo;. If you see <code>[2/1] [U_]</code>, then there is a gap where a U should be. The computer goes on running as if nothing had happened. And therein lies the danger. If nobody looks, you are driving without a spare wheel for months and do not know it. So have <code>mdadm --monitor</code> send you a mail. A RAID that nobody watches only postpones the misfortune.</p>
{steps('Replace a failed disk in /dev/md0', [
    'Find the failed member in <code>cat /proc/mdstat</code> or <code>sudo mdadm --detail /dev/md0</code>.',
    'Mark it failed if the kernel has not, and remove it: <code>sudo mdadm /dev/md0 --fail /dev/sdd1 --remove /dev/sdd1</code>.',
    'Fit the new disk and copy the partition table from the good disk, for example <code>sudo sfdisk -d /dev/sdc | sudo sfdisk /dev/sdd</code>.',
    'Add the new partition: <code>sudo mdadm /dev/md0 --add /dev/sdd1</code>, and watch the rebuild in /proc/mdstat.',
    'Save the array in the config with <code>sudo mdadm --detail --scan | sudo tee -a /etc/mdadm/mdadm.conf</code> and run <code>sudo update-initramfs -u</code> once, after creating an array.'])}
<p>The fifth step mentions <code>update-initramfs -u</code>. On Fedora, RHEL and on Ubuntu from 26.04 on the start package is built by dracut, and there it is <code>dracut -f</code>.</p>
{note('RAID is not a backup. A mirror copies a deleted file, a ransomware encryption or a broken update to every disk at once. RAID keeps a server running when a disk dies, and backups bring back data that is gone.', 'warn')}
''', kw=['RAID', 'RAID 0', 'RAID 1', 'RAID 5', 'RAID 6', 'RAID 10', 'mirror', 'parity', 'striping', 'mdadm', '/proc/mdstat', 'degraded array', 'rebuild', 'resync', 'mdadm.conf', 'RAID is not a backup'])

K.lesson('swap', 'Swap: room for memory pages on disk', f'''
<h3>The side table</h3>
<p>You are working at a desk, and it is full. You could stop. Or you put the papers that you have not touched since this morning on a side table in the corridor. If you need one of them, you have to get up. That is slow. But you can go on working.</p>
<p>Swap is this side table. It is space on the disk onto which the kernel moves memory pages that nobody has asked for in a long time. It is not a replacement for memory. A disk is a thousand times slower. If the desk is far too small and you are constantly running into the corridor, then you no longer get any work done at all, and the computer feels as if it had frozen. This state has a name of its own, thrashing.</p>
{cmdtable([
    ('swapon --show', 'Active swap areas', 'swapon --show'),
    ('fallocate -l 2G /swapfile', 'Make a 2 GiB file', 'sudo fallocate -l 2G /swapfile'),
    ('chmod 600 /swapfile', 'Only root may read swap, it holds memory contents', 'sudo chmod 600 /swapfile'),
    ('mkswap FILE or DEV', 'Write a swap signature', 'sudo mkswap /swapfile'),
    ('swapon FILE, swapoff FILE', 'Start and stop using it', 'sudo swapon /swapfile'),
    ('/swapfile none swap sw 0 0', 'The /etc/fstab line that turns it on at boot', 'echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab'),
    ('sysctl vm.swappiness=10', 'How eagerly the kernel swaps (0 to 200, default 60)', 'cat /proc/sys/vm/swappiness')])}
{run('Add a swap file, use it, remove it', """cd "$(mktemp -d)"
fallocate -l 256M swapfile
chmod 600 swapfile
mkswap swapfile
swapon swapfile
swapon --show
free -h | grep -E 'total|Swap'
swapoff swapfile
cat /proc/sys/vm/swappiness""", note='mkswap keeps the first 4 KiB page for its header, so 256 MiB of file gives 268431360 bytes of swap. The priority -2 was chosen by the kernel, because the swap area had none set. swapoff moves any swapped pages back into RAM before it lets go. A swappiness of 60 is the kernel default.', root=True)}
<p>Four steps, and only the second one needs an explanation. Why <code>chmod 600</code>? Because what is lying on the side table comes from memory, and in memory there are passwords, keys and letters. If the file could be read by everyone, everyone could leaf through it. <code>swapon</code> would grumble too.</p>
<p>How much does one need? For a server a few gigabytes are usually enough, as a cushion. It gives you time to notice that memory is running short. For a laptop that you want to put into hibernation, the whole of the memory has to fit in there, since that is where it is written when you switch off.</p>
{note('Without chmod 600, mkswap warns about insecure permissions, because any user could read memory contents of other programs from the file. A file with holes (made by truncate) can be rejected by swapon, so use fallocate or dd.', 'warn')}
''', kw=['swap', 'swap file', 'swap partition', 'mkswap', 'swapon', 'swapoff', 'swapon --show', 'fallocate', 'swappiness', 'vm.swappiness', 'fstab swap line', 'hibernation', 'free -h swap'])

K.lesson('backup', 'Backups with tar and rsync', f'''
<h3>The one chapter that you will be glad of one day</h3>
<p>Everything up to now protects against a broken disk. But disks are not the most frequent reason for lost data. The most frequent reason is somebody who deletes something. After that come programs that write nonsense, burglars who encrypt everything, a cup of coffee, and a burst pipe above the cellar.</p>
<p>A RAID does not help against any of them. If you delete a file by mistake, then it is deleted on both disks, instantly and conscientiously. A mirror shows everything. Mistakes too.</p>
<p>A backup is a copy from earlier, in another place. Both words matter. There is an old rule for this with three numbers: 3 copies of everything that is important, on 2 different kinds of device, 1 of them away from home. Today many add two more: one that nobody can overwrite, not even you, and zero errors when restoring it. Because as long as you have not tried out whether it can be restored, you do not have a backup. You have a hope.</p>
{table(['Kind', 'What it copies', 'Restore needs'], [
    ['Full', 'everything, every time', 'the one full backup'],
    ['Incremental', 'what changed since the last backup of any kind', 'the full backup and every incremental after it, in order'],
    ['Differential', 'what changed since the last full backup', 'the full backup and the newest differential'],
    ['Snapshot (rsync --link-dest)', 'a complete folder tree each day, unchanged files are hard links', 'just copy the folder of that day back']])}
<p>Think of a diary. A full one: you copy the whole book every evening. Safe and tedious. An incremental one: every evening you only copy the page of today. Quick, but in order to have the whole book, you need all the pages without a gap. A differential one: every evening everything since Sunday. It grows during the week, but you only ever need two parts.</p>
{run('A full and an incremental tar backup', """mkdir -p site/img
echo '<h1>Home</h1>' > site/index.html
echo 'body{}' > site/style.css
echo PNG > site/img/logo.png
tar --sort=name -czf full.tar.gz --listed-incremental=site.snar site
tar -tzf full.tar.gz
echo '<p>new</p>' > site/news.html
tar --sort=name -czf incr1.tar.gz --listed-incremental=site.snar site
tar -tzf incr1.tar.gz
mkdir restore
tar -xzf full.tar.gz -C restore --listed-incremental=/dev/null
tar -xzf incr1.tar.gz -C restore --listed-incremental=/dev/null
ls restore/site""", note='The snapshot file site.snar remembers what was saved. The second run stores only news.html, plus the folder entries tar needs to restore deletions. A restore unpacks the full archive and then each incremental one in order. --listed-incremental=/dev/null while extracting tells tar to apply the incremental information.')}
<p>The second archive contains only <code>news.html</code>, since nothing else is new. How did <code>tar</code> know this? From the small file <code>site.snar</code>, in which it noted what was there last time. When restoring, first the full one is unpacked and then the small one. In the correct order. If one is missing in the middle, there is a hole.</p>
{run('rsync: mirror a folder, then keep daily snapshots', """mkdir -p site/img
echo '<h1>Home</h1>' > site/index.html
echo 'body{}' > site/style.css
echo PNG > site/img/logo.png
rsync -a site/ mirror/
rm site/style.css
rsync -a --delete --dry-run -v site/ mirror/ | grep -v bytes
rsync -a --delete site/ mirror/
ls mirror
mkdir snaps
rsync -a site/ snaps/day1/
echo new > site/img/banner.png
rsync -a --link-dest=../day1 site/ snaps/day2/
ls -i snaps/day1/index.html snaps/day2/index.html
du -sh snaps/day1 snaps/day2""", note='-a keeps permissions, owners, times and links. The trailing slash on site/ means the contents of site. --delete removes files from the copy that are gone from the source, so try it with --dry-run first. With --link-dest, unchanged files in day2 are hard links to day1, so the inode numbers are equal and day2 needs almost no extra space, yet each day is a complete tree. rsync creates only the last folder of the target path, which is why snaps is made first.')}
<p>The second part of this box is my recommendation for almost everybody. <code>--link-dest</code> makes a complete folder for every day. <code>day1</code>, <code>day2</code>, <code>day3</code>, each with all the files. You can simply go in and take one out, without any special program. And still it takes hardly any space, since a file that has not changed is not copied but only gets a second name. Look at the numbers of <code>ls -i</code>: the same card, 730541, in both folders. You know this from the chapter on files.</p>
<p>And pay attention to <code>--delete</code>. It makes the copy equal to the original, and that means it also deletes. If somebody has emptied the original by mistake, the mirror will be empty tonight as well. For that reason a mirror alone is not enough. You need days, so that you can go back.</p>
{cmdtable([
    ('rsync -a SRC/ user@host:DEST/', 'Copy to another machine over ssh', 'rsync -a --delete /srv/web/ backup@nas:/backups/web/'),
    ('restic -r REPO backup PATH', 'Encrypted, deduplicated snapshots to disk, sftp or S3', 'restic -r /mnt/usb/restic backup /home'),
    ('borg create REPO::NAME PATH', 'Deduplicated, compressed, optionally encrypted archives', 'borg create /mnt/usb/borg::{now} /home'),
    ('pg_dump, mysqldump', 'Consistent dumps of a running database, instead of copying its files', 'pg_dump shop > shop.sql')])}
<p><code>restic</code> and <code>borg</code> do the same as the box with rsync, only better: they encrypt, they notice when two files have the same pieces, and they can check themselves. If you are starting afresh today, take one of the two. And for databases there is the last line. Their files change while you are copying them, and what you get then is a photograph of somebody blinking. Ask the database for a copy instead, with <code>pg_dump</code> or <code>mysqldump</code>.</p>
''', kw=['backup', '3-2-1 rule', 'full backup', 'incremental backup', 'differential backup', 'tar --listed-incremental', 'snapshot file', 'restore test', 'rsync', 'rsync -a', 'rsync --delete', 'rsync --dry-run', 'rsync --link-dest', 'hard link snapshots', 'restic', 'borg', 'pg_dump'])

K.lesson('practice', 'Practice: grow storage with LVM and add swap', f'''
<h3>Your turn</h3>
<p>Two empty disks and a server that needs more room. You build the pool, cut out a volume, make it larger, and set up a swap file. If LVM says no in between, read the message calmly. It contains the number that you need.</p>
{lab('LVM and swap on the practice server', [
    ('Make /dev/sdc an LVM physical volume.', 'sudo pvcreate /dev/sdc', [{'out': 'Physical volume "/dev/sdc" successfully created'}]),
    ('Create the volume group vgdata from /dev/sdc.', 'sudo vgcreate vgdata /dev/sdc', [{'out': 'Volume group "vgdata" successfully created'}]),
    ('Create a 15 GiB logical volume named web in vgdata.', 'sudo lvcreate -n web -L 15G vgdata', [{'out': 'Logical volume "web" created'}]),
    ('Make an ext4 file system with the label web on it.', 'sudo mkfs.ext4 -L web /dev/vgdata/web', [{'out': 'Creating filesystem with 3932160 4k blocks'}]),
    ('Create /srv/web and mount the volume there.', 'sudo mkdir /srv/web && sudo mount /dev/vgdata/web /srv/web', [{'exists': '/srv/web'}, {'code': 0}]),
    ('Add /dev/sdd to the volume group.', 'sudo vgextend vgdata /dev/sdd', [{'out': 'successfully extended'}]),
    ('Grow web by 8 GiB together with its file system.', 'sudo lvextend -r -L +8G /dev/vgdata/web', [{'out': 'is now 6029312 \\(4k\\) blocks long'}]),
    ('Show the size of /srv/web in readable units.', 'df -h /srv/web', [{'out': r'vgdata-web\s+23G'}]),
    ('Create a 1 GiB file /swapfile that only root can read and write.', 'sudo fallocate -l 1G /swapfile && sudo chmod 600 /swapfile', [{'mode': ['/swapfile', '600']}]),
    ('Turn /swapfile into swap and switch it on.', 'sudo mkswap /swapfile && sudo swapon /swapfile', [{'cmd': r'swapon'}, {'code': 0}]),
    ('Check the swap total with free in readable units.', 'free -h', [{'out': r'Swap:\s+3\.0Gi'}])])}
''', kw=['LVM lab', 'lvextend practice', 'swap file practice', 'vgextend practice'])

K.lesson('levels', 'Storage safety from school to research', f'''
<h3>Two questions that somebody must have answered</h3>
<p>With backups there are two numbers that should be settled before something happens. How much may be lost? If you back up every night, it can be up to a day. For a blog this is no matter. For a shop it is every order since yesterday. This number is called the RPO. And: how long may it take until everything is running again? This is the RTO. If 4 TB have to be fetched back over a slow line, it can be three days, and it is good to know this before and not during it.</p>
<p>The two answers do not come from the technicians. They come from those to whom the data belong. The technicians then say what it costs.</p>
{ladder(
    '<p>Keep important files in more than one place, for example on a laptop and on a USB disk or a cloud drive, and check now and then that you can open the copies.</p>',
    '<p>Use LVM for volumes that will grow, RAID 1 or RAID 10 on servers that must survive a disk failure, a swap file sized to the workload, and automatic backups with rsync, restic or borg on a timer. Watch /proc/mdstat and SMART health, and test a restore every few months.</p>',
    '<p>Snapshots (LVM, btrfs, ZFS) give consistent backups of running systems. ZFS and btrfs join volume management, RAID and checksums in one file system, so they detect silent corruption. Cloud setups use replicated block storage, object storage with versioning and object lock against ransomware, and off-site copies in another region. Recovery time objective (RTO) and recovery point objective (RPO) set how fast and how recent a restore must be.</p>',
    '<p>Research on large disk fleets studies failure rates, latent sector errors and silent data corruption, and erasure codes such as Reed-Solomon, used in big storage systems, keep data safe with far less extra space than mirroring. Deduplication research shapes tools like borg and restic, which split data into content-defined chunks so a small change only stores a small new piece.</p>')}
{scene('the RAID that was mistaken for a backup', '<p>A small company kept its files on a RAID 1 server and saw no need for backups. Ransomware encrypted the shared folder, and the mirror copied every encrypted block to the second disk within seconds. Both disks were healthy and the data was gone. The new setup kept RAID 1 for uptime, added nightly restic snapshots to a disk that is only mounted during the backup, and a weekly copy to object storage with object lock, following the 3-2-1 rule. The first restore test found that the database needed pg_dump instead of a file copy.</p>')}
<h3>A second example: the wedding pictures from the Lofoten</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ingeborg and Sander photograph weddings. They have a small server in their studio on the Lofoten, with two disks as RAID 1. &ldquo;It is all there twice,&rdquo; Sander says to every couple.</p>
<p>In August Ingeborg clears up. She wants to delete the test pictures and types <code>rm -r 2026-0*</code> in the wrong folder. It takes four seconds until she notices. Eleven weddings.</p>
<p>The RAID is in perfect condition. <code>[2/2] [UU]</code>. Both disks agree in every detail that there is nothing there any more.</p>
<p>What saves them is something that Ingeborg&rsquo;s sister had set up in spring, and about which they had both groaned. Every night at three <code>restic</code> sends everything that is new to a rented storage space on the mainland. They have never looked at it since. Now they type <code>restic snapshots</code>, and there it stands, last night, 03.00. <code>restic restore latest --target /srv/restore --include /srv/photos/2026-0</code>. After six hours all eleven weddings are back. Only the pictures of this morning are missing, and they are still on the memory card.</p>
<p>Afterwards they change two things. Once a month, on the first Monday, one of them fetches back a random picture and looks at it. And Sander now says something different to the couples: &ldquo;It is there twice here, and once somewhere else, and from every day.&rdquo;</p>
<h3>A wrong belief: &ldquo;we have a RAID, so we have a backup&rdquo;</h3>
<p>The sentence is said every day in some office, and it is one of the most expensive ones there are. Remember what each protects against. RAID protects against standstill: a disk dies and you go on working. A backup protects against loss: something is gone, and you fetch it back. One is the spare tyre and the other is the insurance. Whoever has one still needs the other.</p>
<h3>What you should take with you</h3>
<ul><li>PV, VG, LV: throw the disks together, then cut out pieces. Always leave something in the pool.</li><li><code>lvextend -r</code> makes the land and the house larger at the same time.</li><li>RAID 1 or 10 for few disks, RAID 6 for many large ones. And somebody has to look at the state.</li><li>Swap is a cushion and not extra memory. The file needs 600.</li><li>3 copies, 2 kinds, 1 away from home, and several days to which you can go back.</li><li>What has not been restored as a test is not a backup.</li></ul>
<p>Something for today: choose one file whose loss would really hurt you. Then answer honestly: where is the second copy, where is the third, and from which day is it. If you have an answer for all three, fetch it back once, right now, and open it. If not, you know what you will be doing this evening.</p>
''', kw=['3-2-1 backups', 'ZFS', 'btrfs', 'silent corruption', 'object lock', 'ransomware backup', 'RTO', 'RPO', 'erasure coding', 'Reed-Solomon', 'deduplication', 'restore testing'])

K.quiz('e', 'Which LVM layer is a pool made of one or more disks?', ['Physical volume', 'Volume group', 'Logical volume', 'Extent'], 1, 'The group.', 'A volume group.')
K.quiz('e', 'Which command lists logical volumes?', ['pvs', 'vgs', 'lvs', 'lsblk -l'], 2, 'LV.', 'lvs.')
K.quiz('e', 'Which RAID level only mirrors the data?', ['RAID 0', 'RAID 1', 'RAID 5', 'RAID 6'], 1, 'Two copies.', 'RAID 1.')
K.quiz('e', 'Which command switches on a swap file?', ['mount', 'swapon', 'mkswap', 'free'], 1, 'Swap on.', 'swapon, after mkswap.')
K.quiz('m', 'What does lvextend -r add to a plain lvextend?', ['It reboots', 'It also resizes the file system on the volume', 'It removes the old size', 'It makes a snapshot'], 1, 'Resize fs.', 'It calls resize2fs or xfs_growfs.')
K.quiz('m', 'The volume group is full. How do you get more space for a volume?', ['vgextend with a new disk, then lvextend', 'mkfs again', 'pvmove', 'lvremove'], 0, 'Grow the pool.', 'Add a PV to the VG.')
K.quiz('m', 'Why must a swap file have mode 600?', ['Speed', 'It holds memory contents that other users must not read', 'swapon requires 600', 'To save space'], 1, 'Secrets in RAM.', 'mkswap warns about insecure permissions.')
K.quiz('m', 'What does rsync --delete do?', ['Deletes the source', 'Removes files from the copy that no longer exist in the source', 'Deletes old backups', 'Deletes temporary files'], 1, 'Exact mirror.', 'Try it with --dry-run first.')
K.quiz('m', 'What does /proc/mdstat show with [2/1] [U_]?', ['A healthy mirror', 'A mirror with one of two disks missing', 'A RAID 0', 'A rebuild finished'], 1, 'One up.', 'The array is degraded.')
K.quiz('h', 'Why is RAID 1 not a backup?', ['It is too slow', 'Deletions and encryption are copied to every disk at once', 'It needs more disks', 'It cannot be restored'], 1, 'Mirror copies mistakes.', 'Backups keep older versions.')
K.quiz('h', 'An incremental tar backup chain is full, incr1, incr2. What do you need to restore the latest state?', ['incr2 only', 'full and incr2', 'full, incr1 and incr2 in order', 'full only'], 2, 'Every link.', 'Incrementals build on each other.')
K.quiz('h', 'How does rsync --link-dest save space?', ['It compresses files', 'Unchanged files become hard links to the previous snapshot', 'It skips folders', 'It deletes old days'], 1, 'Same inode.', 'Each day still looks complete.')
K.quiz('h', 'Two 10 GB disks are in one volume group without RAID, holding one big volume. One disk dies. What happens?', ['Nothing', 'Half the files survive for sure', 'The volume is lost and must be restored from backup', 'LVM rebuilds it'], 2, 'No redundancy.', 'LVM alone has no copies.')
K.quiz('x', 'Why should a database be backed up with pg_dump instead of copying its data folder while it runs?', ['pg_dump is faster', 'A file copy of a running database can catch files in an inconsistent state', 'The folder is hidden', 'rsync cannot read it'], 1, 'Consistency.', 'Or copy a snapshot taken with the database in a safe state.')

K.calc('e', 'An LVM extent is 4 MiB. How many extents does a 12 GiB volume need?', '3072', 'GiB to MiB, then divide.', ['12 GiB = 12288 MiB.', '12288 ÷ 4.', eq('3072 extents')], check=3072)
K.calc('e', 'RAID 1 with two 4 TB disks. How many TB can you use?', '4', 'A mirror.', ['Both disks hold the same data.', 'Usable is one disk.', eq('4 TB')], check=4)
K.calc('m', 'RAID 5 with 4 disks of 8 TB. How many TB are usable?', '24', 'One disk for parity.', ['(n − 1) × s.', '(4 − 1) × 8.', eq('24 TB')], check=24)
K.calc('m', 'RAID 6 with 6 disks of 4 TB. How many TB are usable?', '16', 'Two disks for parity.', ['(n − 2) × s.', '(6 − 2) × 4.', eq('16 TB')], check=16)
K.calc('h', 'A 20 GiB disk loses 1 MiB to LVM metadata and keeps only whole 4 MiB extents. How many extents does it give?', '5119', 'Subtract, divide, round down.', ['20 GiB = 20480 MiB.', '20480 − 1 = 20479 MiB.', eq('⌊20479 ÷ 4⌋ = 5119')], check=5119)
K.calc('h', 'mkswap keeps a 4096 byte header. How many bytes of swap does a 1 GiB (1073741824 byte) file give?', '1073737728', 'Subtract the header.', ['1073741824 − 4096.', 'The header holds the signature and UUID.', eq('1073737728 bytes')], check=1073737728)
K.calc('x', 'Daily rsync snapshots with --link-dest: 50 GB of data, 1 GB of files change each day. About how many GB do 30 days use?', '79', 'One full copy plus changes.', ['The first day stores 50 GB.', 'Each of the next 29 days stores about 1 GB of new files.', eq('50 + 29 × 1 = 79 GB')], check=79)

K.must('LVM layers', 'pvcreate makes PVs, vgcreate pools them into a VG, lvcreate cuts LVs. pvs, vgs, lvs list them. Extents are 4 MiB.')
K.must('Growing', 'lvextend -r -L +SIZE grows the volume and its file system online. vgextend adds a disk, pvmove empties one, snapshots freeze a moment.')
K.must('RAID', '0 stripes, 1 mirrors, 5 survives one failure with (n − 1) × s, 6 survives two with (n − 2) × s, 10 mirrors pairs. mdadm and /proc/mdstat. RAID is not a backup.')
K.must('Swap', 'fallocate, chmod 600, mkswap, swapon, a line in /etc/fstab. swapon --show and free -h. vm.swappiness sets how eagerly the kernel swaps.')
K.must('Backups', '3-2-1 rule. tar --listed-incremental for full and incremental archives, rsync -a --delete (with --dry-run first), --link-dest snapshots, restic or borg. Test restores.')

T = K.topic(
    slug='lvm-raid-backup', topic='lvm-raid-backup',
    step=(3, 'Storage', 'lx-admin-3', 'Partition and format disks, mount them by hand and at boot, keep them healthy and growing, and make storage flexible and safe with LVM, RAID, swap and backups.', 'Advanced'),
    title='LVM, RAID, swap and backups', short='LVM, RAID and backups', badge='3.2', minutes=60, added='2026-11-23',
    lead='Make storage flexible with LVM volumes that grow while mounted, survive a broken disk with RAID, give the kernel swap space, and keep data safe with tar and rsync backups that you have actually restored.',
    desc='LVM physical volumes, volume groups, logical volumes and extents, pvcreate, vgcreate, lvcreate, lvextend -r, vgextend, pvmove and snapshots, RAID levels 0, 1, 5, 6 and 10 with mdadm and /proc/mdstat, replacing a failed disk, swap files with fallocate, mkswap and swapon, swappiness, the 3-2-1 backup rule, tar full and incremental archives, rsync mirrors and --link-dest snapshots, restic and borg.',
    summary='LVM volumes, software RAID, swap files, and backups with tar and rsync.',
    keywords=['LVM', 'pvcreate', 'vgcreate', 'lvcreate', 'lvextend', 'RAID', 'mdadm', 'swap', 'mkswap', 'swapon', 'backup', 'tar', 'rsync'],
    recap='<p>LVM pools disks into volume groups and cuts logical volumes that grow online with lvextend -r. RAID keeps data available when disks fail, but only backups bring back deleted or encrypted data. Swap files give the kernel room for idle memory pages. Backups follow the 3-2-1 rule with tar, rsync, restic or borg, and restores are tested.</p>')
