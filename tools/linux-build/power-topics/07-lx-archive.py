# Power tools 3.2: archives and compression. tar create, list, extract, -C, --exclude, --strip-components,
# -z -j -J --zstd -a, tar over pipes and ssh, --listed-incremental, gzip gunzip zcat -k -c -d -l -t -r and levels,
# bzip2, xz -T0, zstd, zip and unzip. Sources: GNU tar manual (sections on blocking, compression and incremental
# dumps), tar(1), gzip(1) and the GNU gzip manual, bzip2(1), xz(1), zstd(1), zip(1) and unzip(1) from Info-ZIP,
# RFC 1951 (DEFLATE) and RFC 1952 (gzip format), CVE-2024-3094 (xz-utils 5.6.0 and 5.6.1).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('tar', 'tar: many files in, one archive out', f'''
<h3>One parcel instead of forty letters</h3>
<p>You want to send forty photographs to your aunt. You could post forty envelopes. Each needs a stamp and an address, and one of them is bound to go missing. Or you take a box, put all forty in it, stick it down, and write the address on it once. If the aunt opens it, everything lies there exactly as you put it in, in the same small stacks.</p>
<p>A box of this kind for files is called an archive. It is one single file in which many others are contained, together with their names, their folders, the permissions, the owner and the time of the last change. On Linux the box is called <code>tar</code>. The name comes from &ldquo;tape archive&rdquo;, since in 1979 such things were written on magnetic tapes, one after another, from the beginning of the reel to the end.</p>
<p>One thing surprises almost everybody. tar on its own does not make anything smaller. It is a cardboard box and not a vacuum bag. Packing and squeezing are two different jobs, and on Linux they are done by two different tools. In the next lesson comes the second.</p>
{cmdtable([
    ('tar -cvf NAME.tar FILES', 'Create an archive (c create, v list names, f file name follows)', 'tar -cvf logs.tar logs'),
    ('tar -tvf NAME.tar', 'List what is inside without extracting (t table)', 'tar -tvf logs.tar'),
    ('tar -xvf NAME.tar', 'Extract everything into the current folder (x extract)', 'tar -xvf logs.tar'),
    ('tar -xvf NAME.tar -C DIR', 'Extract into another folder (it must exist)', 'tar -xvf logs.tar -C restore'),
    ('tar -xvf NAME.tar PATH', 'Extract only one member', 'tar -xvf logs.tar logs/app.log'),
    ('tar -rvf NAME.tar FILE', 'Append a file to an uncompressed archive', 'tar -rvf logs.tar notes.txt')])}
<p>The letters look like a secret code but are only three words and one addition. <code>c</code> for create, <code>t</code> for the table of contents, <code>x</code> for extract. And with each goes <code>f</code> for file, and directly after it the name of the archive. Almost everything that you will ever do with tar is one of these three.</p>
{run('Making, reading and unpacking a tar archive', """tar -cvf logs.tar --sort=name logs
ls -l logs.tar
tar -tf logs.tar
mkdir restore
tar -xvf logs.tar -C restore
ls -R restore
tar -tf logs.tar poem.txt""", note='--sort=name makes the order stable, without it tar uses the order the file system returns. The archive is 10240 bytes even though the two logs hold under 400 bytes, the next lesson explains why. Asking for a member that is not inside gives exit status 2.')}
<p>Look at the second command. The two logs together hold less than 400 bytes, and the archive has 10,240. The box is thirty times as heavy as its content. This is due to the tape. tar writes in blocks of 512 bytes and in addition fills everything up to 10,240, because that is how a tape drive wanted it in those days. With large contents this carries no weight. With tiny ones it looks comical, and as soon as you compress it, the empty space disappears again.</p>
<p>With <code>-t</code> you look into the box without unpacking it. Always do this with an archive that somebody else has made. There are two reasons for it. You see how much will come out. And you see whether everything lies neatly in one folder or whether three hundred loose files will be spread all over your desk. People call the second kind a &ldquo;tar bomb&rdquo;. Nobody means any harm by it as a rule, and yet it takes you half an hour to clear up.</p>
<p><code>-C restore</code> means: go into this folder first, and unpack it there. This is the simplest protection against such surprises. Make an empty folder and unpack into it.</p>
{play('lx-tar')}
<p>In the animation you can choose what is packed and in which format. You see how one block after another goes into the box and how it is squeezed afterwards. Pack the same thing twice, once without and once with compression, and compare the sizes at the end.</p>
{note('The f option takes the next word as the archive name, so keep f last in a bundle: tar -cvf out.tar works, tar -cfv out.tar makes an archive called v. The dash is optional for the first bundle, so tar cvf is the same as tar -cvf.', 'warn')}
<p>The trap with the <code>f</code> has a simple explanation. After <code>f</code> tar takes the next word as the name of the file. If you write <code>-cfv</code>, then the next thing after the f is a v, and so you get an archive that is called v. Remember it as a sentence: &ldquo;c, v, and the file is called.&rdquo; The f comes last because it announces something.</p>
''', kw=['tar', 'tar -c', 'tar -x', 'tar -t', 'tar -v', 'tar -f', 'tar -C', 'archive', 'extract', 'tape archive'])

K.lesson('squeeze', 'Compression: gzip, bzip2, xz and zstd', f'''
<h3>How you write a letter more briefly</h3>
<p>Suppose you have to copy this out by hand: &ldquo;ha ha ha ha ha ha ha ha ha ha&rdquo;. You would probably write: &ldquo;10 times ha&rdquo;. Anybody who reads it knows exactly what is meant, and not a letter has been lost. You have made use of a repetition.</p>
<p>A compressor does nothing else. It looks for what is repeated and writes, instead of the repetition, a reference to it: &ldquo;the same as 340 characters ago, 12 letters long&rdquo;. Texts are full of repetitions. In a log every line begins with the date. In a table the same names stand again and again. So they shrink to a fifth or a tenth.</p>
<p>This also tells you when it does not work. A photo in JPEG format has already been squeezed. The repetitions are out. If you put it into a compressor again, it becomes smaller by one per cent, or even a little larger, because the packaging weighs something too. A suitcase on which you have already sat once does not get any flatter the second time.</p>
<p>And something important: the opposite of compressing gives back exactly what was there before, down to the last bit. This is different from a photo or a piece of music, where something may be left out because the eye or the ear does not notice. In an account book no digit may be missing.</p>
{table(['Tool', 'Suffix', 'tar letter', 'Speed and size'], [
    ['gzip', '<code>.gz</code>, <code>.tgz</code>', '<code>-z</code>', 'fast, good, available everywhere (DEFLATE, RFC 1951)'],
    ['bzip2', '<code>.bz2</code>', '<code>-j</code>', 'slower, a bit smaller than gzip (Burrows-Wheeler blocks of 900 kB)'],
    ['xz', '<code>.xz</code>', '<code>-J</code>', 'slowest to pack, smallest, quick to unpack (LZMA2)'],
    ['zstd', '<code>.zst</code>', '<code>--zstd</code>', 'very fast at both ends, size close to xz at high levels']])}
{cmdtable([
    ('gzip FILE', 'Replace FILE with FILE.gz', 'gzip access.log'),
    ('gzip -k FILE', 'Keep the original too', 'gzip -k report.csv'),
    ('gunzip FILE.gz', 'Decompress (same as gzip -d)', 'gunzip access.log.gz'),
    ('zcat FILE.gz', 'Print the decompressed text, file untouched', 'zcat access.log.gz | grep ERROR'),
    ('gzip -l FILE.gz', 'Show compressed and original sizes', 'gzip -l backup.tar.gz'),
    ('gzip -t FILE.gz', 'Test that the file is not damaged', 'gzip -t backup.tar.gz'),
    ('gzip -9 FILE', 'Best compression (-1 fastest, -6 default)', 'gzip -9 big.sql'),
    ('xz -T0 FILE', 'xz using every CPU core', 'xz -T0 -k dump.sql'),
    ('tar -czf NAME.tar.gz DIR', 'Create a gzip compressed tarball', 'tar -czf site.tar.gz site'),
    ('tar -xf NAME.tar.xz', 'Extract any of them: GNU tar detects the compression itself', 'tar -xf linux-6.8.tar.xz')])}
{run('Compressing the same file four ways', """seq 1 20000 > numbers.txt
gzip -k numbers.txt
bzip2 -k numbers.txt
xz -k numbers.txt
ls -l numbers.txt*
gzip -l numbers.txt.gz
zcat numbers.txt.gz | tail -n 2
gzip -t numbers.txt.gz && echo "gzip file is fine"
gzip numbers.txt""", note='seq makes 20000 numbered lines, 108894 bytes of very repetitive text. Each tool keeps its own copy with -k. The last line fails because numbers.txt.gz already exists, gzip never overwrites without -f.')}
<p>Here there are twenty thousand numbered lines, 108,894 bytes. gzip makes 45,016 out of it, bzip2 makes 25,147, xz makes 4,948. xz therefore wins by a wide margin. Is it always the best then? No. It is particularly strong with this very regular content, and it takes a lot of time. The compressors are like ways of packing a suitcase. gzip throws the things in, presses down, and is finished. xz folds every shirt, rolls up the socks and puts them into the shoes. If the suitcase is to travel round the world a thousand times, the effort is worth it. If you only want to carry it next door, it is not.</p>
<p>As a rule of thumb: <code>zstd</code> is the good choice for almost everything new. It is as quick as gzip or quicker and packs better. <code>gzip</code> if you do not know what the other side has, because everybody can read gzip. <code>xz</code> if something is packed once and downloaded a thousand times.</p>
<p>Two peculiarities can be seen in the box. gzip normally replaces the original. Afterwards only the <code>.gz</code> is there. If you want to keep both, write <code>-k</code> for keep. And the last command refuses to work, because a file with this name already exists. That is not a breakdown, it is politeness.</p>
<p><code>zcat</code> in the middle is a small convenience: it shows the content without unpacking the file. There are also <code>zless</code> and <code>zgrep</code>. In the folder of the logs most older files are packed, and with these you can search in them as if they were not.</p>
{run('Compressed tarballs', """tar -czf home.tar.gz --sort=name scripts notes.txt
tar -tzvf home.tar.gz
tar -cJf home.tar.xz --sort=name scripts notes.txt
file home.tar.gz home.tar.xz
tar -czf nologs.tar.gz --exclude='*.log' --sort=name logs scripts
tar -tf nologs.tar.gz""", note='--exclude skips matching names. The logs folder is still stored, just without the .log files inside it.')}
<p>Now the two jobs are joined together. First tar, then the compressor. With one extra letter tar does both in one go: <code>z</code> for gzip, <code>J</code> for xz. The result is called <code>.tar.gz</code> or <code>.tgz</code>, and people call it a tarball. When unpacking you do not even have to say which it was. <code>tar -xf</code> looks inside and recognises it by itself.</p>
{note('Text, logs and databases compress very well, often to a fifth of their size or less. Photos (JPEG), videos and zip files are already compressed and hardly shrink, so do not waste CPU on them.', 'tip')}
<h3>Why it matters that everything is packed together first</h3>
<p>If you have two hundred small text files that resemble one another, you can compress each one separately, or first put them all in one box and then compress the box. The second gives a much smaller result. The compressor can only make use of a repetition that it sees. If every file is packed on its own, it starts from the beginning each time, and does not know that the same heading already stood in the last one. This is the reason why <code>.tar.gz</code> is often smaller than <code>.zip</code> with the same content. And it has a price, about which the next lesson speaks.</p>
''', kw=['gzip', 'gunzip', 'zcat', 'bzip2', 'xz', 'zstd', 'tar -z', 'tar -J', 'tar -j', 'tar.gz', 'tgz', 'compression level', 'DEFLATE', 'LZMA'])

K.lesson('zip', 'zip and unzip: the format everyone can open', f'''
<h3>The filing cabinet with a list on the door</h3>
<p>A tarball is like a parcel that is sewn up. If you want the letter at the very bottom, you have to unpack everything that lies on top of it. A zip file is more like a filing cabinet. Every sheet lies in its own drawer, each one squeezed on its own, and on the door hangs a list saying what is in which drawer. If you want one single sheet, you read the list, pull out one drawer, and have it.</p>
<p>That is the price and the gain. zip becomes a little larger, because the compressor starts anew with every file. But you can take one file out of a gigantic archive without reading the rest.</p>
{cmdtable([
    ('zip NAME.zip FILES', 'Make or update a zip with files', 'zip notes.zip notes.txt poem.txt'),
    ('zip -r NAME.zip DIR', 'Include folders and everything inside (-r recursive)', 'zip -r site.zip site'),
    ('unzip -l NAME.zip', 'List the contents', 'unzip -l site.zip'),
    ('unzip NAME.zip', 'Extract into the current folder', 'unzip site.zip'),
    ('unzip NAME.zip -d DIR', 'Extract into DIR (created if needed)', 'unzip site.zip -d /tmp/site'),
    ('unzip -o NAME.zip', 'Overwrite existing files without asking', 'unzip -o site.zip'),
    ('zip -e NAME.zip FILES', 'Ask for a password (weak ZipCrypto, do not trust it for secrets)', 'zip -e tax.zip tax.pdf')])}
{run('Working with zip files', """zip notes.zip notes.txt poem.txt
zip -r notes.zip scripts
unzip -l notes.zip
unzip notes.zip -d copy
ls -R copy""", note='zip adds new members to an existing zip file. Small files are stored without compression because deflating them would not save space.')}
<p>Look at the words behind the names. &ldquo;stored 0%&rdquo; means: the file is so tiny that squeezing would not bring anything, so it was put in as it is. &ldquo;deflated 19%&rdquo; means: 19 per cent smaller. Deflate is the name of the method, and it is the same one that gzip uses.</p>
<p>The second command adds something to an existing archive. That works because the list on the door is at the end of the file and can simply be rewritten.</p>
<p>So when do you take which? Zip, if the other person uses Windows or a Mac and is supposed to open the thing with a double click. Tar, if Linux speaks to Linux, because zip handles owners and permissions only half-heartedly. You will notice this at the latest when, after unpacking, a script can no longer be started.</p>
{note('unzip asks before replacing an existing file. In a script, use -o to overwrite or -n to never overwrite, so it does not stop and wait for an answer.', 'warn')}
<p>By the way, many files that you use every day are secretly zip files. A <code>.docx</code> from Word, a <code>.xlsx</code> from Excel, an <code>.epub</code> for the e-reader, an app for Android. Copy a Word document, unpack the copy with <code>unzip</code>, and look inside. There lie a few text files and a folder with the pictures. If you ever have to get the original pictures out of a long document, this is the quickest way.</p>
''', kw=['zip', 'unzip', 'zip -r', 'unzip -l', 'unzip -d', 'unzip -o', 'central directory', 'zip vs tar'])

K.lesson('backup', 'Real backups: pipes, ssh, increments and safety', f'''
<h3>The spare key that nobody has tried out</h3>
<p>A spare key lies with the neighbours. It has been there for six years. One evening you stand in front of the door, ring at their place, fetch it, and it does not fit, because you had the lock changed three years ago. For three years you had not had a spare key. You had had a feeling.</p>
<p>It is the same with backups. A backup that nobody has ever restored is a feeling. This lesson is about making a key out of the feeling.</p>
{cmdtable([
    ('tar -czf - DIR | ssh HOST "cat > DIR.tgz"', 'Stream a backup to another machine', "tar -czf - site | ssh backup@vault 'cat > site.tgz'"),
    ('ssh HOST "tar -czf - DIR" | tar -xzf -', 'Pull a folder from a server and unpack it here', "ssh web1 'tar -czf - /etc/nginx' | tar -xzf -"),
    ('tar -cf - DIR | tar -xf - -C DEST', 'Copy a tree and keep every permission and time', 'tar -cf - project | tar -xf - -C /mnt/usb'),
    ('tar -xf NAME.tar --strip-components=1', 'Drop the top folder of each member when extracting', 'tar -xf app-2.1.tar.gz --strip-components=1'),
    ('tar -g snap.file -czf FULL.tgz DIR', 'Incremental: the next run with the same snap file stores only changes', 'tar -g home.snar -czf mon.tgz /home'),
    ('sha256sum NAME.tar.gz', 'Fingerprint the archive to check it later', 'sha256sum backup.tar.gz > backup.sha256')])}
{run('Streaming and checking archives', """tar -czf - --sort=name logs | tar -tzf -
mkdir mirror
tar -cf - scripts | tar -xf - -C mirror
ls -l mirror/scripts
tar -czf app.tar.gz --sort=name logs
mkdir flat
tar -xzf app.tar.gz -C flat --strip-components=1
ls flat
sha256sum app.tar.gz > app.sha256
sha256sum -c app.sha256""", note='The first tar writes a compressed stream to its standard output and the second reads it from standard input. --strip-components=1 removed the logs/ prefix, so the files landed straight inside flat.')}
<p>The dash after <code>-f</code> is unusual. It stands for &ldquo;not a file but the pipe&rdquo;. So a tar can pack at the front, and another can unpack at the back, and in between nothing touches a disk. In the second example a folder is copied in this way, with all the permissions and times.</p>
<p>If you put an <code>ssh</code> in between, the second tar runs on another computer. <code>tar -czf - photos | ssh anna@other 'tar -xzf - -C /backup'</code> packs here, sends it through the wire, and unpacks there. You do not need room for an intermediate file on either side. When the disk is so full that not even the archive would fit on it, this is often the only way out.</p>
<p><code>--strip-components=1</code> cuts off the first folder from the names. Many programs come in an archive in which everything lies in a folder such as <code>tool-2.4.1</code>. If you do not want this folder, you take it off while unpacking.</p>
<p><code>sha256sum</code> at the end calculates a checksum. It is a kind of fingerprint made of 64 characters. If only a single bit in the file changes, a completely different one comes out. You calculate it once when you make the archive and once more when it has arrived. If the two are the same, nothing happened on the way.</p>
{steps('A backup you can trust', [
    'Archive with paths relative to a known folder, for example tar -czf home.tgz -C / home, so restores land where you expect.',
    'Run tar -tzf on the result (or gzip -t) to prove the file is readable.',
    'Store a sha256sum next to it and check it after every copy.',
    'Keep at least one copy on another machine or disk. A backup on the same disk dies with it.',
    'Practise a restore into an empty folder. A backup that was never restored is only a hope.'])}
{lab('Pack and unpack', [
    ('Create a tar archive <code>logs.tar</code> of the <code>logs</code> folder.', 'tar -cvf logs.tar logs', [{'cmd': r'^tar\s'}, {'exists': 'logs.tar', 'type': 'f'}]),
    ('List what is inside <code>logs.tar</code> without extracting it.', 'tar -tvf logs.tar', [{'cmd': r'-\w*t'}, {'out': 'logs/app\\.log'}]),
    ('Create a gzip compressed tarball <code>home.tar.gz</code> of <code>scripts</code> and <code>notes.txt</code>.', 'tar -czvf home.tar.gz scripts notes.txt', [{'cmd': r'-\w*z'}, {'exists': 'home.tar.gz', 'type': 'f'}]),
    ('Extract <code>home.tar.gz</code> into the <code>projects</code> folder using -C.', 'tar -xzvf home.tar.gz -C projects', [{'cmd': r'-C\s+projects'}, {'exists': 'projects/scripts/hello.sh', 'type': 'f'}]),
    ('Compress <code>poem.txt</code> with gzip but keep the original file.', 'gzip -k poem.txt', [{'exists': 'poem.txt.gz', 'type': 'f'}, {'exists': 'poem.txt', 'type': 'f'}]),
    ('Read the compressed poem without unpacking it to a file.', 'zcat poem.txt.gz', [{'cmd': r'zcat|gzip\s+-\w*c|gunzip\s+-\w*c'}, {'out': 'Twinkle'}]),
    ('Make <code>photos.zip</code> with the whole <code>photos</code> folder inside.', 'zip -r photos.zip photos', [{'cmd': r'zip\s+-r'}, {'exists': 'photos.zip', 'type': 'f'}])])}
<h3>Only what has changed</h3>
<p>If you pack up the same 200 gigabytes every night, although only 300 megabytes have changed, you waste time and room. That is why there is the incremental backup. On Sunday everything, on the following nights only what is new. tar can do this with <code>--listed-incremental</code>. It keeps a small notebook of what it has already packed.</p>
<p>It has a drawback that you should think of beforehand. If you want to restore on Friday, you need the Sunday and Monday and Tuesday and Wednesday and Thursday, in this order. If one is broken, the chain ends there. So make a full one regularly, and do not let the chains grow too long. Special programs such as <code>borg</code> or <code>restic</code> do this work much more cleverly. They cut all the files into pieces, store each piece only once, and encrypt everything. For your own computer they are the better choice today. The ideas behind them are the ones from this lesson.</p>
<h3>A second example: the photographs of the mountain rescue</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A mountain rescue team in the Austrian Alps has documented its missions with photographs for twelve years. They are on a computer in the station, and every night a script writes a <code>photos.tar.gz</code> to an external drive. Annemarie, who is new and has taken over the technology, reads through the steps above and feels uneasy.</p>
<p>She goes through them one after another. Does it contain what it should? <code>tar -tzf photos.tar.gz | wc -l</code> says 31,200. In the folder there are 48,900 pictures. She looks closer. The archive stops in the middle of 2024. Since then the external drive had been too small, and tar had broken off every night with the message &ldquo;No space left on device&rdquo;. The message went to a log that nobody read. The file was there every morning, with today&rsquo;s date.</p>
<p>The rest is quickly told. A larger drive, one that they pay for out of the coffee money. A line in the script that looks at the exit status and sends a mail. <code>zstd</code> left out, since photographs do not shrink anyway, which halves the time. A second copy at the place of the deputy head. And on the first Monday of every month somebody fetches three pictures at random from the backup and looks at them.</p>
<p>Not a single picture was lost. It was luck, and Annemarie says so to everyone who asks.</p>
''', kw=['tar -f -', 'tar ssh', 'backup', 'strip-components', 'incremental backup', 'listed-incremental', 'snapshot', 'sha256sum', 'restore test', '3-2-1'])

K.lesson('levels', 'Archives and compression from school to research', f'''
<h3>Three, two, one</h3>
<p>People who have to do with backups professionally have a rule that can be counted on one hand. Three copies of everything that matters. On two different kinds of storage. One of them in another place. The reason for each number is a story that has happened to somebody. The second copy lay on the same disk. Both were in the same house, and the cellar flooded.</p>
<p>In recent years a fourth number has been added: at least one copy that cannot be changed. If malware encrypts the computer, it also looks for the connected backup drive and encrypts that too. A copy that is unplugged, or for which deletion has been switched off for thirty days, survives it.</p>
{ladder(
    '<p>tar puts many files into one. gzip, xz and zip make files smaller by storing repeated parts only once. Always look inside an archive before unpacking it.</p>',
    '<p>A tar file is a sequence of 512 byte blocks: a header block per member (name, mode, owner, size, time, checksum) followed by its data padded to whole blocks, then two zero blocks. GNU tar writes in records of 20 blocks, 10240 bytes. DEFLATE combines LZ77 back references (a 32 KiB window) with Huffman codes. xz uses LZMA2 with windows of many megabytes, which is why it compresses better and needs more memory.</p>',
    '<p>The POSIX pax format (ustar plus extended headers) removes the old 100 character name and 8 GiB size limits, and GNU tar can write it with --format=pax. Compressed tarballs are not seekable, so extracting the last member reads the whole stream, while zip seeks through its central directory. zstd adds long range matching and trained dictionaries that compress many tiny similar files (such as JSON records) far better than any general method. Reproducible builds need stable archives: --sort=name, --mtime and --owner=0 --group=0 --numeric-owner give byte identical tarballs.</p>',
    '<p>Compression research balances ratio, speed and memory. Asymmetric numeral systems (ANS, Jarek Duda, 2009) give entropy coding as tight as arithmetic coding at the speed of Huffman, and power zstd and Apple LZFSE. Neural compressors using learned probability models now beat classic tools on text and images but are far too slow for daily use. Supply chain security joined the field in 2024 when CVE-2024-3094 showed a backdoor hidden in the build scripts of xz-utils 5.6.0 and 5.6.1, caught by Andres Freund through a half second slowdown in ssh logins.</p>')}
{scene('the 4 a.m. restore', '<p>A developer deletes a customer table by mistake. The nightly job has run <code>pg_dump shop | zstd -T0 &gt; /backup/shop-2026-11-22.sql.zst</code> and copied it to another region, with a sha256 file beside it. The on-call engineer checks the checksum, runs <code>zstd -dc shop-2026-11-22.sql.zst | psql shop_restore</code> into a fresh database, copies the missing rows back, and the shop is fixed before customers wake up.</p>')}
<p>Read this story again from the point of view of what had been prepared beforehand. A checksum lay beside it. The copy was in another region. It was restored not over the real database but beside it, and only the missing rows were copied. None of this can be thought up at four in the morning. It has to be there already.</p>
<h3>A wrong belief: I have a RAID, or it is all in the cloud</h3>
<p>Two disks that keep the same content protect you if one of them breaks. They do not protect you from yourself. If you delete a folder, it is gone on both disks, in the same second. A folder that synchronises itself with the cloud behaves in the same way: it faithfully carries out your mistake everywhere. A backup is something that still knows yesterday. If the system cannot give you the state of last Tuesday, it is not one, no matter how good it is otherwise.</p>
<h3>What you should take with you</h3>
<ul><li>tar packs many files into one and does not make them smaller. <code>c</code> make, <code>t</code> look, <code>x</code> unpack, <code>f</code> and then the name.</li><li>A compressor uses repetitions. Text shrinks a lot, photos do not shrink at all.</li><li><code>.tar.gz</code> for Linux to Linux, <code>.zip</code> for everybody else.</li><li>Look inside with <code>-t</code> before you unpack, and unpack into an empty folder.</li><li>A backup only counts when somebody has fetched something back from it.</li></ul>
<p>Something for today: pack a folder that means something to you, with <code>tar -czf</code>. Calculate the checksum. Then create an empty folder, unpack it there, and compare the two with <code>diff -r original copy</code>. If diff says nothing, everything is the same. You have then done what most people never do in their whole lives with their backups: tried out the key.</p>
''', kw=['tar format', '512 byte block', 'record size', 'ustar', 'pax', 'LZ77', 'Huffman', 'LZMA2', 'ANS', 'reproducible builds', 'CVE-2024-3094', 'xz backdoor'])

K.quiz('e', 'Which command creates an archive called site.tar from the folder site?', ['tar -xvf site.tar site', 'tar -cvf site.tar site', 'tar -tvf site site.tar', 'gzip site'], 1, 'c for create.', 'c creates, v lists names, f names the archive.')
K.quiz('e', 'How do you look inside backup.tar.gz without extracting it?', ['tar -xzf backup.tar.gz', 'tar -tzf backup.tar.gz', 'cat backup.tar.gz', 'gunzip backup.tar.gz'], 1, 't for table.', 'tar -t lists the members.')
K.quiz('e', 'What happens to notes.txt after gzip notes.txt?', ['Nothing, a copy is made', 'It is replaced by notes.txt.gz', 'It is deleted with no copy', 'It is renamed to notes.zip'], 1, 'gzip replaces by default.', 'Use -k to keep the original.')
K.quiz('e', 'Which format opens on Windows without extra software?', ['.tar.xz', '.zip', '.bz2', '.zst'], 1, 'The common one.', 'Windows and macOS open zip files natively.')
K.quiz('m', 'Which tar letter selects xz compression?', ['-z', '-j', '-J', '-x'], 2, 'Capital letter.', '-z gzip, -j bzip2, -J xz.')
K.quiz('m', 'Where does tar -xf app.tar -C /opt put the files?', ['In the current folder', 'Inside /opt', 'In /tmp', 'It fails'], 1, 'C changes folder.', '-C makes tar work inside that folder.')
K.quiz('m', 'Why does tar -cfv out.tar notes.txt go wrong?', ['v is not an option', 'f takes the next word as the name, so the archive is called v', 'tar needs -z', 'notes.txt is too small'], 1, 'f takes a value.', 'Keep f last in the bundle.')
K.quiz('m', 'Which reads a compressed log without creating any new file?', ['gunzip app.log.gz', 'zcat app.log.gz', 'gzip -k app.log.gz', 'tar -xf app.log.gz'], 1, 'cat for gz.', 'zcat prints the decompressed data to standard output.')
K.quiz('m', 'Why do JPEG photos hardly shrink in a tar.gz?', ['tar skips images', 'They are already compressed', 'gzip only reads text', 'They are too big'], 1, 'Little repetition left.', 'Compressed data has almost no patterns left to remove.')
K.quiz('h', 'What does tar -cf - project | tar -xf - -C /backup do?', ['Deletes project', 'Copies the tree to /backup keeping modes and times', 'Makes a file called -', 'Compresses project'], 1, 'Dash means a stream.', '-f - writes to stdout and reads from stdin.')
K.quiz('h', 'What does --strip-components=1 do when extracting app-2.1/bin/run?', ['Skips the file', 'Writes it as bin/run', 'Writes it as run', 'Strips the permission bits'], 1, 'Drop one leading folder.', 'One path element is removed from the front.')
K.quiz('h', 'A tar holds one 100 byte file. Why is it 10240 bytes?', ['tar adds a picture', 'Blocks of 512 bytes are written in records of 20 blocks', 'The file is copied 100 times', 'It is compressed backwards'], 1, 'Blocking.', 'GNU tar pads the archive to a whole 10240 byte record.')
K.quiz('x', 'Why can zip extract its last member faster than tar.gz can?', ['zip files are smaller', 'zip has a central directory and compresses each member on its own', 'tar.gz has no names', 'zip uses xz'], 1, 'Seeking.', 'A gzip stream must be read from the start, zip jumps to the member.')

K.calc('e', 'A 400 MB log compresses to 40 MB. What percent of the space is saved?', '90', 'Saved over original.', ['Saved: 400 − 40 = 360 MB.', '360 ÷ 400 = 0.9.', eq('90%')], check=90)
K.calc('e', 'How many 512 byte data blocks does tar use for a 1300 byte file?', '3', 'Round up.', ['1300 ÷ 512 ≈ 2.54.', 'Partial blocks are padded to a whole block.', eq('3 blocks')], check=3)
K.calc('m', 'Total blocks for one 1300 byte file in a tar, counting its header and the two end blocks?', '6', 'Header plus data plus end.', ['Header: 1 block.', 'Data: 3 blocks.', 'End marker: 2 blocks.', eq('1 + 3 + 2 = 6 blocks')], check=6)
K.calc('m', 'An archive needs 25 blocks of 512 bytes. GNU tar writes 10240 byte records. How many bytes is the file?', '20480', 'Records of 20 blocks.', ['25 blocks need 2 records of 20 blocks.', 'Each record is 10240 bytes.', eq('2 × 10240 = 20480 bytes')], check=20480)
K.calc('m', 'gzip -l shows compressed 2500 and uncompressed 10000. What is the ratio column (percent saved)?', '75', 'One minus the fraction.', ['2500 ÷ 10000 = 0.25.', '1 − 0.25 = 0.75.', eq('75.0%')], check=75)
K.calc('h', 'xz takes 120 s on one core. With xz -T0 on 8 cores and perfect scaling, how many seconds?', '15', 'Divide by cores.', ['Cores: 8.', '120 ÷ 8 = 15.', eq('15 seconds (real runs scale a little worse)')], check=15)

K.must('tar', 'tar -cvf make, -tvf list, -xvf extract, -C DIR to choose the folder. Keep f last, the next word is the archive name.')
K.must('Compress', 'tar -z gzip, -j bzip2, -J xz, --zstd. GNU tar detects the method when extracting. gzip replaces the file, -k keeps it.')
K.must('Read packed files', 'zcat, xzcat and bzcat print without unpacking. gzip -l shows sizes, gzip -t tests the file.')
K.must('zip', 'zip -r out.zip dir, unzip -l to look, unzip -d DIR to place, -o to overwrite. Best for sharing with Windows and Mac users.')
K.must('Backups', 'Stream with -f - over ssh, strip a top folder with --strip-components, check with tar -t and sha256sum, test a restore.')

T = K.topic(
    slug='archives', topic='archives',
    step=(3, 'Finding and packing files', 'lx-power-3', 'Search the file tree with find and xargs, and bundle and compress files with tar, gzip, xz and zip.', 'Intermediate'),
    title='Archives and compression: tar, gzip, xz and zip', short='tar, gzip and zip', badge='3.2', minutes=45, added='2026-11-23',
    lead='Bundle files and folders with tar, shrink them with gzip, bzip2, xz and zstd, share them as zip files, and build backups that stream over ssh and can be trusted.',
    desc='tar create, list and extract with -C, --exclude and --strip-components, compressed tarballs with -z -j -J and --zstd, gzip gunzip zcat with -k -l -t and levels, bzip2, xz -T0, zip and unzip, tar over pipes and ssh, incremental backups, checksums, and how the tar format and DEFLATE work.',
    summary='tar -c -t -x, gzip and xz, zip and unzip, streaming backups and checking them.',
    keywords=['tar', 'gzip', 'gunzip', 'zcat', 'xz', 'bzip2', 'zstd', 'zip', 'unzip', 'tar.gz', 'archive', 'compress', 'backup'],
    recap='<p>tar bundles, compressors shrink one stream, so a folder becomes a .tar.gz or .tar.xz. zip does both per file and opens everywhere. Stream archives with -f -, and check every backup by listing it and restoring it.</p>')
