# Internals and advanced 2.1: files inside. Directory entries and inodes, what an inode holds, inode numbers and
# df -i, running out of inodes, the seven file types, hard links and symbolic links (link counts, dangling links,
# cross-device links, protected_hardlinks), rename and unlink, file descriptors and open file descriptions, files
# that are deleted but still open (lsof +L1, /proc/PID/fd), the VFS, the page cache, write-back and fsync.
# Sources: inode(7), stat(2), stat(1), link(2), symlink(7), unlink(2), rename(2), open(2), close(2), dup(2), fsync(2),
# sync(1), proc(5) (/proc/PID/fd and fdinfo), lsof(8), find(1) (-inum, -samefile, -xtype), mkfifo(1), debugfs(8),
# mke2fs(8) (-N), df(1), the kernel documentation (filesystems/vfs.rst, admin-guide/sysctl/fs.rst protected_hardlinks,
# admin-guide/sysctl/vm.rst dirty_ratio and dirty_expire_centisecs).
# Real boxes run in the build container: file types and links as the user learner, inode exhaustion on a 64 MiB
# ext4 image with only 64 inodes mounted from a loop device, and a deleted file that a Python process still holds.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('inode', 'Names, inodes and data', f'''
<h3>The house without a name</h3>
<p>In a village there is a house. Somebody lives in it, it has a roof and a garden, and in the land register it has a number: 639888. On the signpost at the village entrance it says &ldquo;Mill&rdquo;. On an old map it says &ldquo;Schneider&rsquo;s&rdquo;. The postman calls it &ldquo;the one with the dog&rdquo;. They all mean the same house. The names are not on the house. They are on signs that point to it.</p>
<p>If somebody takes one of the signs down, nothing happens to the house. If somebody writes a new name on it, no one has to move out. The house is only pulled down when there is no longer a single sign that points to it, and when nobody is inside any more.</p>
<p>This is exactly how files work on Linux, and most people use them for years without knowing it. What you call a &ldquo;file name&rdquo; is a sign. The house is called an inode, and it has only a number.</p>
{table(['An inode holds', 'An inode does not hold'], [
    ['the type and the permission bits', 'the name, which lives in the folder'],
    ['the owner and group (as numbers)', 'the path, a file can have several'],
    ['the size and the block or extent list', ''],
    ['the times: access, modify, change, birth', ''],
    ['the link count: how many names point to it', '']])}
<p>Read the table with the picture in your head. In the land register stands everything about the house: to whom it belongs, how big it is, when it was last altered, on which plots its rooms lie, and how many signs point to it. What does not stand there is a name. And a folder? A folder is the post with the signs. A list of pairs: name, number. Nothing else.</p>
<p>From this simple idea a good many riddles solve themselves. Why does <code>mv</code> take no time at all for a file of 50 gigabytes as long as it stays on the same disk? Because only a sign is rewritten. Why may you delete a file that does not belong to you and that you may not even read, if the folder belongs to you? Because deleting means taking down a sign, and the post is yours. Why does renaming not change the date of the file? Because nothing about the house has changed.</p>
{play('lx-inode')}
<p>In the animation there are five operations. In each one look at three things: the list of names, the number in the inode, and the counter for the links. With <code>mv</code> the counter remains the same and only the name changes. With the hard link and <code>rm</code> the counter goes from 1 to 2 and back to 1, and the data does not notice any of it.</p>
{run('The seven file types and their inodes', """echo 'Buy milk' > notes.txt
mkdir box
ln -s notes.txt link
mkfifo pipe
ls -lid notes.txt box link pipe
stat -c '%n: inode %i, %h links, %F' notes.txt box link pipe /dev/null
ls -id / /home .""", note='The first column of ls -i is the inode number, and the first letter of the mode is the type: - regular file, d directory, l symbolic link, p named pipe (FIFO), c character device such as /dev/null, b block device such as /dev/sda, s socket. A new folder starts with 2 links, its name in the parent and its own . entry, and every subfolder adds one more for its .. entry. The root folder of an ext4 file system is always inode 2, which is what / shows. Inode numbers are only unique inside one file system, and /home shows a low number too because it is a separate file system in the build container.')}
<p>In the first letter of each line it says what kind of house it is. And here you see how far this idea goes: a folder is a file. A pipe is a file. <code>/dev/null</code> is a file. All of them have an inode, all of them have an owner and rights, and all of them can be addressed with the same commands.</p>
<p>Look at the folder <code>box</code>, freshly made and empty. It already has 2 links. Who points to it? The sign <code>box</code> in the folder above, and the dot inside it. <code>.</code> is a completely ordinary sign that points to itself. If you make a subfolder in it, the counter jumps to 3, because its <code>..</code> points back up.</p>
<p>Four times stand in every inode, and three of them are often confused. modify (mtime) is when the content was last altered. That is what <code>ls -l</code> shows. change (ctime) is when something about the inode was altered, the rights for example, or the number of links. access (atime) is when it was last read, and for reasons of speed it is only updated now and then. And birth says when the file was made. If a colleague swears that they did not touch a file, and mtime is old but ctime is from this morning, then somebody has changed the rights or the name. <code>stat</code> shows you all four.</p>
{run('Run out of inodes while the disk is nearly empty', """mkdir -p /mnt/tiny
cd "$(mktemp -d)"
truncate -s 64M disk.img
mkfs.ext4 -q -N 64 disk.img
mount -o loop disk.img /mnt/tiny
for i in $(seq 1 70); do touch /mnt/tiny/f$i || break; done
df -i /mnt/tiny
df -h /mnt/tiny
umount /mnt/tiny
debugfs -R 'ls -l /' disk.img 2> /dev/null | head -n 5""", note='mkfs.ext4 -N 64 makes a file system with only 64 inodes. The first 11 are reserved (2 is the root folder, 11 is lost+found), so touch fails at the 54th file with “No space left on device”, although df -h shows 56M free. df -i shows 100 % of inodes used. Real servers hit this with millions of tiny files, such as session files or a mail queue. debugfs reads the image directly and shows the inode number, the mode in octal (40755 is a folder, 100644 a regular file) and the link count of each entry.', root=True)}
<p>The land register has a fixed number of pages. With ext4 it is laid down when the file system is made. If they have all been used up, nobody can build any more, even if there is a whole meadow free. That is what happens here: 1 per cent full and still &ldquo;No space left on device&rdquo;. The message is not lying. It only does not say which space. So with this error always type both, <code>df -h</code> and <code>df -i</code>.</p>
''', kw=['inode', 'inode number', 'ls -i', 'stat', 'directory entry', 'dentry', 'link count', 'data blocks', 'extents', 'file types', 'regular file', 'named pipe', 'FIFO', 'mkfifo', 'character device', 'block device', 'socket file', 'df -i', 'inode exhaustion', 'No space left on device', 'mkfs.ext4 -N', 'debugfs'])

K.lesson('links', 'Hard links and symbolic links', f'''
<h3>Two kinds of signs</h3>
<p>You can put up a second sign for the same house. There are two different kinds, and nearly all the confusion about links comes from throwing them together.</p>
<p>The first kind points directly to the house, to the number in the land register. This is a hard link. It is just as good as the first sign. There is no original and no copy. Whoever comes later cannot tell which one was there first.</p>
<p>The second kind is a note on which it says: &ldquo;Go to the signpost called Mill and follow it.&rdquo; This is a symbolic link, a symlink. It does not know the house. It knows only a name. If somebody takes the sign &ldquo;Mill&rdquo; down, the note is still hanging there, but it leads nowhere.</p>
{table(['', 'Hard link (ln)', 'Symbolic link (ln -s)'], [
    ['What it is', 'a second name for the same inode', 'a small file that holds a path'],
    ['Inode', 'the same number', 'its own inode, type l'],
    ['Link count', 'goes up by one', 'does not change'],
    ['Target removed', 'the data stays while any name is left', 'the link dangles and opening it fails'],
    ['Across file systems', 'no (Invalid cross-device link)', 'yes'],
    ['To folders', 'no', 'yes'],
    ['Typical use', 'snapshots that share unchanged files (rsync --link-dest), package tools', 'versions (python3 → python3.12), /etc/alternatives, config in a repo']])}
{run('Make, change, delete and break links', """echo 'Call grandma' > notes.txt
ln notes.txt copy
ln -s notes.txt link
ls -li notes.txt copy link
echo 'Water plants' >> copy
cat notes.txt
rm notes.txt
cat copy
cat link
find . -xtype l
ln copy /dev/shm/copy
ln /etc/hostname myhost""", note='notes.txt and copy share one inode with link count 2, so text added through copy appears in notes.txt. After rm notes.txt the data is still there under the name copy. The symbolic link stores only the path notes.txt, so it now dangles and cat fails. find -xtype l finds such broken links. A hard link to /dev/shm fails, because it is another file system (tmpfs). The last line fails for a different reason: Ubuntu sets fs.protected_hardlinks = 1, so you may only hard link files you own or can read and write, which stops tricks with links to root’s files in shared folders.')}
<p>Follow the numbers in the first column. <code>notes.txt</code> and <code>copy</code> have the same one, 639888, and the counter is 2. They are one house with two signs. If you write something in through one, it is there through the other. After <code>rm notes.txt</code> the text is still complete. <code>rm</code> does not delete a file. It takes down a sign. Only when the counter arrives at 0 is the house cleared.</p>
<p>The symlink has a number of its own and is 9 bytes in size. Why nine? Count: <code>notes.txt</code> has nine letters. That is all that there is in it.</p>
<p>At the end there are two refusals. <code>/dev/shm</code> is another file system, a different village with a different land register. The number 639888 means a quite different house there, or none. So hard links only work within one file system. And a file that belongs to root cannot simply be given a second sign by you, for reasons of safety.</p>
{cmdtable([
    ('ln TARGET NAME', 'Hard link: another name for the same inode', 'ln report.pdf report-2026.pdf'),
    ('ln -s TARGET NAME', 'Symbolic link (the target path is stored as text)', 'ln -s /srv/app/releases/v42 /srv/app/current'),
    ('ln -sfn TARGET NAME', 'Replace an existing link, also one that points to a folder', 'ln -sfn releases/v43 current'),
    ('readlink LINK, readlink -f PATH', 'The stored path, or the final real path after all links', 'readlink -f /usr/bin/python3'),
    ('find -samefile F, find -inum N', 'All names of one inode', 'find / -xdev -samefile notes.txt'),
    ('find -xtype l', 'Dangling symbolic links', 'find /etc -xtype l')])}
<p>In everyday life you will need symlinks a hundred times and hard links perhaps once. One of the finest uses is in the second line. A website lies in <code>releases/v42</code>, and <code>current</code> points to it. The new version is put beside it, <code>v43</code>, in peace and quiet. Then the sign is turned round, and in the same instant all visitors see the new one. If something is wrong, you turn it back. No copying, no waiting, no half-finished state in between.</p>
{note('A relative symbolic link is resolved from the folder the link is in, not from your current folder. ln -s ../shared/config.yml app/config.yml works, ln -s shared/config.yml app/config.yml from the parent folder makes a link that points to app/shared/config.yml.', 'warn')}
<p>The trap in this note catches everybody once. The text on the sign is read from where the sign is hanging, and not from where you were standing when you wrote it. If you have doubts, use a complete path that begins with <code>/</code>. Then it does not matter.</p>
''', kw=['hard link', 'symbolic link', 'symlink', 'soft link', 'ln', 'ln -s', 'ln -sfn', 'link count', 'dangling link', 'broken symlink', 'find -xtype l', 'find -samefile', 'find -inum', 'readlink -f', 'Invalid cross-device link', 'protected_hardlinks', 'relative symlink'])

K.lesson('fds', 'Open files: descriptors and deleted files', f'''
<h3>The library card and the bookmark</h3>
<p>When a program opens a file, it does not get the file into its hands. It gets a small number, a file descriptor. From now on it only says: &ldquo;from number 3, please&rdquo;. You saw this in the last chapter but one. Now we look behind it.</p>
{steps('Three tables behind every open file', [
    'Each process has a <b>file descriptor table</b>: small numbers 0, 1, 2, 3 and so on. You see it in <code>/proc/PID/fd</code>.',
    'Each descriptor points to an <b>open file description</b> in the kernel, which holds the current offset and the open flags (read, write, append). After fork, or after dup2, two descriptors share one description, and therefore one offset. That is why the lines of a parent and a child do not overwrite each other in a shared log.',
    'The description points to the <b>inode</b>. The kernel counts open descriptions as well as names, and frees the data only when both reach zero.'])}
<p>There are three stages, and it is the middle one that is interesting. Think of a book in the reading room. Everybody who borrows it gets their own bookmark. You are on page 40, I am on page 200, in the same book, and we do not disturb each other. That is the case if two programs open the same file.</p>
<p>But if a process copies itself, the parent and the child have the same bookmark. If one reads ten pages, the other goes on from there. That sounds impractical, and it is just what one wants. If a script starts five commands one after the other and all of them write to the same log, each one writes on where the last one stopped. With bookmarks of their own they would all begin on page 1 and write over each other.</p>
{run('A file deleted while a program still writes it', """python3 -c 'import time; f = open("big.log", "w"); f.write("x" * 5000000); f.flush(); time.sleep(20)' &
sleep 1
ls -l big.log
rm big.log
ls -l /proc/$!/fd | grep big
lsof -p $! 2> /dev/null | grep deleted
cp /proc/$!/fd/3 rescued.log
ls -l rescued.log
kill $!""", note='After rm the name is gone, but the Python process still has the file open on descriptor 3, so the 5 MB stay on the disk and df does not go down. /proc/PID/fd shows the link with “(deleted)”, and lsof shows the same with the size and the inode number. Copying from /proc/PID/fd/3 rescues the content, which has saved many deleted databases and logs. On a server, <code>sudo lsof +L1</code> lists every open file whose link count is 0.')}
<p>And here is the second half of the sentence about the house: it is only pulled down when no sign points to it any more and nobody is inside. A program has the file open. You delete it. The sign is gone, <code>ls</code> shows nothing. But the program goes on writing calmly, and the disk becomes fuller and fuller. Nobody sees by what.</p>
<p>This is one of the classic riddles. <code>df</code> says 95 per cent. You add up all the folders with <code>du</code> and arrive at 40. The difference is living in houses without a sign. <code>sudo lsof +L1</code> finds them. L1 means: fewer than one link.</p>
<p>It can even be your rescue. As long as the program is running, the file can still be reached through <code>/proc/PID/fd/3</code>, and you can copy it out. So if you have deleted an important file and some program still has it open, then above all do not close the program. You have a door to the house as long as somebody is inside.</p>
{cmdtable([
    ('lsof -p PID', 'Every file, socket and pipe a process has open', 'sudo lsof -p 905'),
    ('lsof FILE, fuser -v FILE', 'Who has this file open (why umount says busy)', 'sudo lsof /var/log/syslog'),
    ('lsof +L1', 'Open files that were deleted (link count 0)', 'sudo lsof +L1'),
    ('lsof -i :PORT', 'Who uses a network port', 'sudo lsof -i :80'),
    (': > FILE', 'Empty a file in place, without deleting it, so writers keep working', 'sudo sh -c ": > /var/log/huge.log"'),
    ('ulimit -n', 'The most descriptors one process may open', 'ulimit -n')])}
<p>The last line but one deserves its place. If a log has grown enormous and you delete it, you gain nothing, as you have just seen. Instead empty it: <code>: &gt; huge.log</code>. The house remains standing, the program stays inside, only the furniture is gone.</p>
<p>What does it look like when a program leaks descriptors? It opens a file for every request and forgets to close it. For days nothing happens. Then it is at 1,024, and from this moment on it can open nothing at all any more, not even its own log in order to tell you about it. Watch the number with <code>ls /proc/905/fd | wc -l</code>, now and in an hour. If it only ever rises, you have found the leak, and a higher limit would merely put off the day.</p>
{note('“Too many open files” (EMFILE) means a process hit its descriptor limit, often 1024. Check <code>ls /proc/PID/fd | wc -l</code> to see whether it leaks descriptors, and raise the limit in the service with LimitNOFILE= only if the program really needs that many.', 'tip')}
''', kw=['file descriptor', 'fd', 'file descriptor table', 'open file description', 'offset', '/proc/PID/fd', 'lsof', 'lsof +L1', 'lsof -i', 'fuser', 'deleted but open', '(deleted)', 'recover deleted file', 'disk full after rm', 'truncate file', 'ulimit -n', 'Too many open files', 'EMFILE', 'LimitNOFILE'])

K.lesson('cache', 'The VFS, the page cache and fsync', f'''
<h3>The tray on the desk</h3>
<p>A secretary does not go down to the cellar with every single sheet that is finished. She puts it on a tray. When the tray is full, or in the evening, she takes the whole pile down in one go. If somebody asks for a sheet in between, she takes it from the tray. That is much faster than the cellar.</p>
<p>The kernel does the same. The tray is called the page cache, and it lies in memory. Every file that is read or written goes over it.</p>
{steps('What happens to a write()', [
    'The <b>VFS</b> (virtual file system) is the common layer that turns open, read and write into calls of the right file system driver: ext4, xfs, vfat, tmpfs, NFS, procfs and so on.',
    'write() copies your data into the <b>page cache</b> in RAM and returns at once. The pages are now <b>dirty</b>: newer in memory than on disk.',
    'Kernel flusher threads write dirty pages to the disk later, after about 30 seconds (vm.dirty_expire_centisecs = 3000) or sooner when too much memory is dirty (vm.dirty_background_ratio and vm.dirty_ratio).',
    '<b>fsync(fd)</b> makes the kernel write a file’s dirty data and metadata to the disk now and waits until the disk confirms it. <code>sync</code> does that for everything. Databases call fsync before they tell you a transaction is saved.',
    'Reads go through the same cache. A file read twice comes from RAM the second time, which is why the buff/cache column of free is large on a healthy server. That memory is given back as soon as programs need it.'])}
<p>So when your program says &ldquo;written&rdquo;, the sheet is on the tray. Nothing more. If the building burns down now, or if somebody pulls the plug, it is gone. For half a minute at most, since then somebody goes to the cellar. In most cases this is a good bargain. Everything is a hundred times faster, and power cuts are rare.</p>
<p>But there are things with which half a minute is too much. When the bank says &ldquo;transferred&rdquo;, it should be so. For this there is <code>fsync</code>: take this one sheet down now, and do not come back until it is lying in the cabinet. Then it is certain, and it takes time.</p>
{table(['Situation', 'What it means for you'], [
    ['power loss right after cp', 'the copy may be incomplete unless you ran sync. Pull a USB stick only after umount or eject'],
    ['a program says “saved”', 'only true after fsync. Editors and databases do it, simple scripts usually do not'],
    ['free shows little free memory', 'normal: look at the available column, which counts cache that can be dropped'],
    ['benchmarking a disk', 'the cache makes reads look too fast. Use fio with --direct=1, or drop the cache first with <code>echo 3 | sudo tee /proc/sys/vm/drop_caches</code> on a test machine only'],
    ['rename to replace a file', 'write a temp file, fsync it, then rename it over the old name. Readers see the old or the new file, never half of one']])}
<p>The first line explains why a USB stick has to be &ldquo;ejected&rdquo;. The copying was finished long ago, it says. In truth a gigabyte is still lying on the tray. <code>umount</code> first carries everything to the cellar and only then says &ldquo;ready&rdquo;. That is why it sometimes takes half a minute, and why one should wait for it.</p>
<p>The third line will come up again in detail in the next chapter, since it has frightened so many people. The kernel uses all the memory that nobody needs as a tray. That is not waste. Empty memory is of no use to anybody.</p>
{shape('Writing a file safely', """write new content to  config.yml.tmp
fsync(config.yml.tmp)          the data is on the disk
rename(config.yml.tmp, config.yml)   atomic switch
fsync(the folder)              the new name is on the disk""", note='This is how editors, package managers and databases avoid half written files after a crash. In shell scripts, mv on one file system is the rename step, and the sync command can do the fsync steps.')}
<p>This recipe is a small work of art, and you should know it if you write programs yourself. You want to replace a settings file. If you open it and write over it, there is a moment in which half of it is the old one and half the new one. If the power goes out precisely then, the program does not start any more tomorrow.</p>
<p>So: write the new one beside it, under a different name. Make sure that it really has arrived. Then turn the sign round, with <code>rename</code>. This happens in one single step that cannot be half done. Whoever looks before sees the old one complete. Whoever looks after sees the new one complete. There is no in-between. Every good editor does it like this when you press Save.</p>
''', kw=['VFS', 'virtual file system', 'page cache', 'buffer cache', 'dirty pages', 'write-back', 'fsync', 'fdatasync', 'sync', 'dirty_ratio', 'dirty_background_ratio', 'dirty_expire_centisecs', 'drop_caches', 'O_DIRECT', 'atomic rename', 'safe file write', 'buff/cache'])

K.lesson('practice', 'Practice: inodes and links on the practice server', f'''
<h3>Your turn</h3>
<p>You give one house several signs, take some down again, and break a symlink on purpose. Before each command write down which number the link counter will have afterwards.</p>
{lab('Inodes and links', [
    ('Show the inode number of notes.txt.', 'ls -i notes.txt', [{'out': r'^\d+ notes\.txt'}]),
    ('Make a hard link called notes-copy.txt.', 'ln notes.txt notes-copy.txt', [{'cmd': r'^ln\s+(?!-s)'}, {'exists': 'notes-copy.txt'}]),
    ('List both with ls -li to see the shared inode and the link count 2.', 'ls -li notes.txt notes-copy.txt', [{'out': r' 2 learner'}]),
    ('Print inode, link count and type of notes.txt with stat -c.', 'stat -c "%i %h %F" notes.txt', [{'out': r'^\d+ 2 regular file$'}]),
    ('Find every name of the same inode in your home folder.', 'find . -samefile notes.txt', [{'out': 'notes-copy.txt'}]),
    ('Make a symbolic link todo that points to notes.txt.', 'ln -s notes.txt todo', [{'cmd': r'ln\s+-s'}]),
    ('Show where todo finally leads.', 'readlink -f todo', [{'out': '/home/learner/notes.txt'}]),
    ('Delete notes.txt.', 'rm notes.txt', [{'cmd': r'^rm\s+notes\.txt'}]),
    ('Read notes-copy.txt, which still has the data.', 'cat notes-copy.txt', [{'out': 'Buy milk'}]),
    ('Try to read todo, which now dangles.', 'cat todo', [{'code': 1}]),
    ('Try a hard link to /etc/hostname, which belongs to root.', 'ln /etc/hostname myhost', [{'out': 'Operation not permitted'}]),
    ('Make a named pipe called jobs.', 'mkfifo jobs', [{'cmd': r'mkfifo\s+jobs'}]),
    ('Show its type letter with ls -l.', 'ls -l jobs', [{'out': r'^p'}])])}
''', kw=['inode lab', 'hard link practice', 'symlink practice', 'mkfifo practice'])

K.lesson('levels', 'Files from school to research', f'''
<h3>Files that never change</h3>
<p>If a sign can be turned round so cheaply, then why not go a step further and never overwrite anything? Newer file systems such as btrfs and ZFS do precisely this. If a block changes, the new content is written to a free place, and then the sign is turned. The old block remains lying there until somebody clears it away. This is called copy on write.</p>
<p>With this a snapshot costs almost nothing: one simply keeps the old signs. You can look at how everything was yesterday, without a copy. And if the power fails, there is no half-written state, because the old one was never touched. It is the recipe from the last box, only built into the file system itself, for everything.</p>
{ladder(
    '<p>A file’s name is like a label on a box. The box (the inode) holds the details and points to the contents. You can stick several labels on one box (hard links) or write down where another box is (symbolic links).</p>',
    '<p>Read inode numbers and link counts, use hard and symbolic links on purpose, check df -i when “No space left” appears on a disk with space, find deleted but open files with lsof +L1, empty logs with : &gt; instead of rm, and write files safely with a temp file, fsync and rename.</p>',
    '<p>Storage engineers plan inode counts (mkfs -N or -i) for millions of small files, use reflinks on XFS and Btrfs (cp --reflink) that share data blocks until one copy changes, deduplicate backups with hard links (rsync --link-dest), tune the dirty page settings for write heavy servers, and debug with debugfs, xfs_db and filefrag.</p>',
    '<p>Research covers crash consistency (studies such as “All File Systems Are Not Created Equal”, OSDI 2014, found many applications that lose data because they rename without fsync), copy on write file systems (Btrfs, ZFS, bcachefs), file systems for persistent memory, and user space file systems with FUSE and io_uring.</p>')}
{scene('the disk that was full with space left', '<p>A PHP web shop suddenly showed errors, and logs said “No space left on device”. df -h showed 40 % free. A colleague ran df -i: 100 % of inodes were used. A broken cleanup job had left 6 million session files in /var/lib/php/sessions. Deleting the old files with <code>find /var/lib/php/sessions -type f -mmin +1440 -delete</code> freed the inodes, and the team fixed the cleanup timer and added an inode alert to the monitoring.</p>')}
<h3>One counter for many kinds of cellar</h3>
<p>There is one more thing hidden in the first step of the list about <code>write()</code>. Your disk is formatted with ext4, the stick with FAT, a folder comes over the network from another computer, and <code>/proc</code> does not exist on any disk at all. And yet <code>cat</code> works with all four, and nobody had to write four versions of <code>cat</code>.</p>
<p>The reason is a layer called VFS, the virtual file system. It is like a reception desk behind which there are several cellars with quite different kinds of shelves. You always say the same thing: open, read, write. The reception passes it on to whoever knows their way around there. That is why somebody can invent a new file system tomorrow, and all the programs in the world will be able to work with it straight away.</p>
<h3>A second example: the disk of the observatory hut</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>An association of amateur astronomers in the Tatra foothills has a hut with a telescope. A small computer takes pictures at night. On Saturday there is to be a meteor shower, and on Friday evening the disk is full. <code>df -h</code>: 100 per cent of 500 gigabytes.</p>
<p>Lucia finds the culprit quickly. A program that controls the dome writes a log, and somebody had set it to &ldquo;write down everything&rdquo;. 310 gigabytes. She deletes it with <code>rm dome.log</code>, and breathes a sigh of relief. <code>df -h</code>: 100 per cent.</p>
<p>She looks once more. The file is gone. The space is not. For a moment she considers restarting the computer. But the control of the dome is on it too, and in the afternoon it had taken an hour until it found its position again.</p>
<p>Then she thinks of the house and of the person inside. <code>sudo lsof +L1</code>. There it stands: <code>domectl</code>, 310 gigabytes, <code>(deleted)</code>. The program has the file open and is writing in it at this moment. She cannot send it out of the house. But she can empty the house from within. In <code>/proc</code> there is still a door: <code>sudo sh -c ': &gt; /proc/1184/fd/4'</code>.</p>
<p><code>df -h</code>: 38 per cent. The dome has not noticed anything. Afterwards she turns the log down and sets up <code>logrotate</code>, with <code>copytruncate</code>, because the program does not know how to open its file anew. In the night to Sunday they count 214 meteors. The disk ends at 61 per cent.</p>
<h3>A wrong belief: a hard link is a backup copy</h3>
<p>Somebody makes <code>ln thesis.odt thesis-safe.odt</code> and feels secure. Two names, both can be opened. But it is one house. If a program writes nonsense into one, it is in the other. A hard link protects against one thing only: against <code>rm</code>. It does not protect against changing, nor against a broken disk. A copy with <code>cp</code> is a second house. And a backup is a second house in a different town.</p>
<h3>What you should take with you</h3>
<ul><li>The name is a sign. The file is the inode. A folder is a list of signs.</li><li><code>rm</code> takes down a sign. The data only go when no sign is left and nobody has the file open.</li><li>Hard link: a second sign to the same number. Symlink: a note with a path on it.</li><li>&ldquo;No space left&rdquo; can also mean the inodes. <code>df -h</code> and <code>df -i</code>.</li><li>Space does not come back after deleting: <code>lsof +L1</code>.</li><li>&ldquo;Written&rdquo; means on the tray. Only <code>fsync</code>, <code>sync</code> or <code>umount</code> bring it to the cellar.</li></ul>
<p>Something for today: type <code>ls -li</code> in your home folder and look at the second number after the rights. Look for a file with more than 1. There will hardly be one. Now make a file, give it a hard link and a symlink, and delete the first name. Read both of the others. One of them answers and one does not, and from now on you know why.</p>
''', kw=['reflink', 'cp --reflink', 'rsync --link-dest', 'deduplication', 'crash consistency', 'copy on write file system', 'Btrfs', 'ZFS', 'bcachefs', 'FUSE', 'filefrag', 'xfs_db', 'mkfs -i'])

K.quiz('e', 'Where is a file’s name stored?', ['In the inode', 'In the folder that contains it', 'In the data blocks', 'In /etc/files'], 1, 'Folder entries.', 'The inode has everything else.')
K.quiz('e', 'Which command shows inode numbers?', ['ls -i', 'ls -n', 'df -h', 'du'], 0, 'i for inode.', 'stat shows it too.')
K.quiz('e', 'What does ln -s make?', ['A hard link', 'A symbolic link', 'A copy', 'A folder'], 1, 's for symbolic.', 'It stores a path.')
K.quiz('e', 'What does the first letter p in ls -l mean?', ['A program', 'A named pipe (FIFO)', 'Protected', 'A partition'], 1, 'Pipe.', 'Made with mkfifo.')
K.quiz('m', 'You delete one of two hard links to a file. What happens to the data?', ['It is deleted', 'It stays, because one name still points to the inode', 'It is moved to the trash', 'It becomes read only'], 1, 'Link count.', 'Freed only at 0.')
K.quiz('m', 'The target of a symbolic link is deleted. What happens?', ['The link is deleted too', 'The link dangles and opening it fails', 'The link keeps the data', 'The target comes back'], 1, 'It stores a path.', 'find -xtype l finds them.')
K.quiz('m', 'touch says “No space left on device” but df -h shows free space. What do you check next?', ['free -h', 'df -i', 'top', 'lsblk'], 1, 'Inodes.', 'Too many small files.')
K.quiz('m', 'Why does ln fail with “Invalid cross-device link”?', ['No permission', 'Hard links cannot span file systems', 'The file is open', 'The disk is full'], 1, 'Inodes are per file system.', 'Use ln -s instead.')
K.quiz('m', 'Why does deleting a big log not free space?', ['rm is slow', 'A process still has the file open', 'The trash keeps it', 'df is cached'], 1, 'Open descriptors.', 'lsof +L1 shows it.')
K.quiz('h', 'How do you empty a log that a service still writes, without restarting it?', ['rm the file', ': > file', 'mv file /tmp', 'chmod 000 file'], 1, 'Truncate in place.', 'Same inode, size 0.')
K.quiz('h', 'What do two descriptors share after dup2 or fork?', ['Nothing', 'One open file description, including the offset', 'Only the name', 'Only the inode number'], 1, 'Shared offset.', 'Appends do not overwrite each other.')
K.quiz('h', 'A program writes a file and the power fails 5 seconds later. Why may the file be missing?', ['Disks are slow', 'The data was still dirty in the page cache, and the program did not call fsync', 'The VFS lost it', 'The inode table is full'], 1, 'Write-back.', 'fsync forces it to disk.')
K.quiz('h', 'Why do editors write to a temp file and then rename it?', ['To save memory', 'rename is atomic, so readers never see a half written file', 'To keep a backup', 'rename is faster than write'], 1, 'Atomic switch.', 'fsync before rename.')
K.quiz('x', 'Why can a new folder have link count 2?', ['A bug', 'Its name in the parent and its own . entry both point to its inode', 'It has two files', 'ext4 counts twice'], 1, '. and the name.', 'Each subfolder adds one for ..')

K.calc('e', 'A file has 3 hard links. You delete 2 of them. What is the link count now?', '1', 'Subtract.', ['3 names.', '3 − 2.', eq('1 link')], check=1)
K.calc('e', 'A folder contains 4 subfolders. What is its link count?', '6', '2 plus one per subfolder.', ['2 for its name and .', '4 subfolders add one .. each.', eq('2 + 4 = 6')], check=6)
K.calc('m', 'mke2fs makes one inode per 16 KiB. How many inodes does a 64 GiB file system get?', '4194304', 'Divide the sizes.', ['64 GiB = 67108864 KiB.', '67108864 ÷ 16.', eq('4194304 inodes')], check=4194304)
K.calc('m', 'Each inode on ext4 is 256 bytes. How many KiB does a table of 4096 inodes use?', '1024', 'Multiply, then divide by 1024.', ['4096 × 256 = 1048576 bytes.', '÷ 1024.', eq('1024 KiB')], check=1024)
K.calc('h', 'A mail server stores 2 million messages, one file each. The file system has 1310720 inodes. How many messages are too many?', '689280', 'Subtract.', ['2000000 messages.', '1310720 inodes, ignoring the reserved ones.', eq('2000000 − 1310720 = 689280')], check=689280)
K.calc('h', 'A deleted log is still open and grows by 30 MB per minute. How many GB does it fill in 10 hours (1 GB = 1000 MB)?', '18', 'Minutes in 10 hours.', ['600 minutes.', '600 × 30 MB = 18000 MB.', eq('18 GB')], check=18)
K.calc('x', 'Dirty pages are written after 30 s at the latest. A program writes 20 MB per second and never calls fsync. At most how many MB can a power cut lose?', '600', 'Rate times delay.', ['Up to 30 s of writes.', '20 MB × 30.', eq('600 MB')], check=600)

K.must('Inodes', 'Name in the folder, everything else in the inode (type, owner, mode, size, times, link count, blocks). ls -i, stat, df -i. Running out of inodes gives No space left on device.')
K.must('File types', '- regular, d folder, l symlink, p FIFO, c and b devices, s socket.')
K.must('Links', 'ln: same inode, count +1, one file system, no folders. ln -s: own inode with a path, can dangle. readlink -f, find -samefile, find -xtype l.')
K.must('Open files', 'Descriptors in /proc/PID/fd, data freed only when no name and no open descriptor are left. lsof +L1, : > file to empty in place.')
K.must('Page cache', 'write lands in RAM as dirty pages, written back within about 30 s. fsync and sync force it. Safe write: temp file, fsync, rename.')

T = K.topic(
    slug='files-inside', topic='files-inside',
    step=(2, 'Files and memory inside', 'lx-adv-2', 'See what files and memory really are to the kernel: inodes, links and open descriptors, the page cache, virtual memory, swapping and the OOM killer.', 'Expert'),
    title='Files inside: inodes, links, open descriptors and the page cache', short='Files inside', badge='2.1', minutes=55, added='2026-11-24',
    lead='Learn what a file really is to the kernel: a name in a folder that points to an inode, hard and symbolic links, descriptors that keep deleted files alive, and the page cache that makes writes fast but needs fsync to be safe.',
    desc='Folder entries and inodes, file types, inode numbers and inode exhaustion on a real ext4 image, hard and symbolic links with cross-device and protected_hardlinks errors, file descriptors and open file descriptions, deleted but open files with lsof and /proc/PID/fd, the VFS, the page cache, write-back, fsync and atomic rename.',
    summary='Inodes, file types, hard and symbolic links, descriptors, deleted open files, page cache.',
    keywords=['inode', 'hard link', 'symbolic link', 'ln', 'link count', 'df -i', 'file descriptor', 'lsof', 'deleted open file', 'VFS', 'page cache', 'fsync', 'dirty pages', 'mkfifo'],
    recap='<p>A folder maps names to inode numbers, and the inode holds the rest of the file. Hard links add names to one inode, symbolic links store a path and can dangle. The kernel frees data only when no name and no open descriptor remain, so lsof +L1 finds space held by deleted files. Writes go to the page cache first, and fsync plus rename makes them safe.</p>')
