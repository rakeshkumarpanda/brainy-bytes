# Foundations 2.2: making, copying, moving, renaming and deleting files and folders, globbing and brace expansion,
# safe habits. Sources: GNU coreutils manual (mkdir, touch, cp, mv, rm, rmdir), bash(1) Pathname Expansion and
# Brace Expansion, glob(7), POSIX file name rules (any byte except / and NUL).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('make', 'Making folders and files: mkdir and touch', f'''
<h3>Boxes before the move</h3>
<p>You are about to move house. In the hall stand empty boxes, and before you pack anything you write on them: kitchen, books, winter clothes. In the box for the books you put two smaller ones, novels and travel. There is nothing in any of them yet. But from now on everything has a place to which it belongs.</p>
<p>On the computer you begin a project in the same way. First you create the folders, then the first empty files, and only then do you fill them. For this you need two commands. <code>mkdir</code> makes folders, and its name comes from &ldquo;make directory&rdquo;. <code>touch</code> makes an empty file.</p>
{cmdtable([
    ('mkdir NAME', 'Make a folder', 'mkdir projects/site'),
    ('mkdir -p A/B/C', 'Make the whole chain, and do not complain if it exists', 'mkdir -p work/2026/nov'),
    ('mkdir -v NAME', 'Say what was made', 'mkdir -v music'),
    ('touch FILE', 'Make an empty file, or update the time of one that exists', 'touch todo.txt'),
    ('echo text &gt; FILE', 'Make a file with one line in it (the &gt; arrow is explained in Shell Power Tools)', 'echo hi &gt; hello.txt')])}
<p>The option <code>-p</code> at <code>mkdir</code> is the one you will need most often. Imagine that you want the box novels inside the box books inside the box living room, and none of the three exists yet. Without <code>-p</code> the command refuses, because it cannot put a box into something that is not there. With <code>-p</code> it makes all of them, from the outside inwards. The p stands for parents. In addition it does not complain if some of them already exist. That is why you find it in almost every script.</p>
<p>The name <code>touch</code> sounds strange for something that creates files. Its real task is a different one: it touches a file, so that the time of the last change is set to now, without changing the contents. Programs that decide by the time whether something has to be done again could be prodded in this way. That it creates the file when it does not exist was only a side effect. Today it is what most people use it for.</p>
{run('Make a small project', '''mkdir site
mkdir site/css site/js
mkdir -p site/images/2026/nov
touch site/index.html site/css/style.css
ls -R site''')}
<p>Read the output of <code>ls -R</code> like a tour of the house. R means that it goes into every room. The first block shows what is in <code>site</code>. The next ones show one room each. The last two are empty, and that is why nothing stands under them. With seven words you have created a small website, without any content, but tidy.</p>
{note('mkdir a/b fails with "No such file or directory" when a does not exist yet. Add -p to create every missing parent.', 'warn')}
<p>If you have many files with a date in their name, write the date backwards: year, month, day. <code>2026-03-07-invoice.txt</code> and <code>2026-11-02-invoice.txt</code> then stand in the right order in every list, by themselves, because sorting by letters and sorting by time give the same result. With <code>7-3-2026</code> in front they would be hopelessly mixed up. This small habit will spare you a great deal of searching in ten years&rsquo; time.</p>
<p>One more piece of advice about names. Use small letters, digits, and a dash instead of a space. <code>holiday-2026.txt</code> can be typed everywhere without quotation marks. <code>Holiday 2026 (new).txt</code> needs them, and in addition the brackets mean something to the shell. A good name is one that nobody has to think about.</p>
''', kw=['mkdir', 'mkdir -p', 'touch', 'file names', 'case sensitive', 'extensions'])

K.lesson('copymove', 'Copying, moving and renaming: cp and mv', f'''
<h3>The photocopier and the hand</h3>
<p>If you put a sheet on the photocopier, there are two sheets afterwards. If you take a sheet out of one folder and put it into another, there is still one. <code>cp</code> is the photocopier, <code>mv</code> is the hand.</p>
{fxs(fx('Copy', '<code>cp SOURCE DEST</code>', 'Copies a file. If DEST is a folder, the copy goes inside it with the same name. Several sources need a folder as DEST.', key=True),
     fx('Copy a folder', '<code>cp -r FOLDER DEST</code>', '-r (recursive) copies the folder and everything inside. -a also keeps times, owners and links, best for backups.', key=True),
     fx('Move or rename', '<code>mv OLD NEW</code>', 'Inside one disk, mv only changes the name, so even a huge folder moves instantly. mv to another disk copies, then deletes.', key=True))}
<p>Both have the same order: first where from, then where to. If you ever get them the wrong way round, read the line aloud: &ldquo;Copy notes to backup.&rdquo;</p>
<p>What happens depends on what the second thing is. If <code>backup</code> is a folder, the sheet is put into it and keeps its name. If there is no <code>backup</code>, then this is the new name of the copy. You wanted to put a file into a folder, had made a typing error in the name of the folder, and now there is a file called <code>bakcup</code>. This is why many people write a slash at the end, <code>cp notes.txt backup/</code>. With this they say: I mean a folder. If it does not exist, there is a message instead of a surprise.</p>
<p>And renaming. There is no command of its own for it. If you take a sheet out of a folder and put it back into the same folder under a different name, you have renamed it. So <code>mv</code> does both.</p>
{run('Copy, rename and move', '''mkdir backup
cp notes.txt backup/
cp notes.txt notes-copy.txt
mv notes-copy.txt todo.txt
cp -r logs backup/
mv todo.txt backup/
ls backup backup/logs''')}
<p>Follow the third and fourth line. First a copy is made with the name <code>notes-copy.txt</code>. Then <code>mv</code> turns it into <code>todo.txt</code>. The file never moved, only its name plate was changed. In the sixth line the same command takes it into the folder <code>backup</code>. The same word, two effects, and the difference lies only in the second place.</p>
<p>There is something surprising about the speed. If you move a folder with forty thousand photographs, it is finished in the blink of an eye. If you copy it, it takes ten minutes. The reason is that a folder is really a list of names, and beside each name stands where the content lies. <code>mv</code> crosses out the name in one list and writes it into another. The photographs themselves do not move at all. Only when the destination is on a different disk do they really have to be carried there.</p>
{cmdtable([
    ('cp -i', 'Ask before overwriting an existing file', 'cp -i a.txt b.txt'),
    ('cp -v', 'Print each copy', 'cp -v *.txt backup/'),
    ('cp -p', 'Keep mode, owner and times', 'cp -p notes.txt old/'),
    ('mv -i', 'Ask before overwriting', 'mv -i draft.txt final.txt'),
    ('mv -n', 'Never overwrite', 'mv -n new.txt old.txt')])}
<p>Both commands have a dangerous habit. If there is already a file with this name at the destination, it is overwritten, without a question and without a sound. The old content is gone. With <code>-i</code> they ask before. For the first months this is a good seat belt.</p>
{note('cp and mv overwrite an existing destination file without asking. Use -i while you learn, or -n when you never want to overwrite.', 'warn')}
<p>With folders, copying needs one word more. <code>cp logs backup/</code> is refused, because a photocopier takes sheets and not cupboards. With <code>-r</code>, for recursive, it goes into the folder and copies everything that is in it, level by level. For a real backup take <code>-a</code> instead. It also keeps the owner, the permissions and the times. Otherwise all the photographs from ten years suddenly have today&rsquo;s date, and a list sorted by time has become useless.</p>
{note('There is no rename command needed: renaming is moving a file to a new name in the same folder.', 'tip')}
''', kw=['cp', 'cp -r', 'cp -a', 'mv', 'rename', 'overwrite', 'cp -i', 'mv -n'])

K.lesson('remove', 'Deleting safely: rm and rmdir', f'''
<h3>The paper shredder</h3>
<p>In an office there is a waste paper basket and a paper shredder. What lies in the basket you can take out again as long as the cleaner has not been. What has gone through the shredder is gone. On the desktop of your computer there is a basket. On the command line there is only the shredder. It is called <code>rm</code>, from &ldquo;remove&rdquo;.</p>
<p>There is no basket, no question, and no way back. Read every line that begins with <code>rm</code> twice before you press Enter.</p>
{cmdtable([
    ('rm FILE', 'Delete files', 'rm old.txt'),
    ('rm -i FILE', 'Ask about each file first', 'rm -i *.log'),
    ('rm -r FOLDER', 'Delete a folder and everything inside it', 'rm -r build'),
    ('rm -f FILE', 'Force: never ask, no error if missing. Dangerous with -r', 'rm -f tmp.txt'),
    ('rmdir FOLDER', 'Delete a folder only if it is empty, a safe choice', 'rmdir empty-folder'),
    ('rm -- -name', 'Delete a file whose name starts with a dash', 'rm -- -weird.txt')])}
<p>In this table there is a gentle command and a brutal one. <code>rmdir</code> deletes a folder only if it is empty. If there is still something in it, it refuses. It is the friendly colleague who asks: &ldquo;There is still a letter in there, is that right?&rdquo; <code>rm -r</code> deletes the folder with everything that is in it, down to the last level. And <code>-f</code> says: do not ask, do not complain, just do it. The two together, <code>rm -rf</code>, are the most famous and most feared line in the whole of Linux.</p>
{run('Delete, and see the safety nets', '''mkdir -p trash/inner
touch trash/a.txt
rmdir trash
rm trash
rm -r trash
ls trash''', note='rmdir refuses because the folder is not empty, rm refuses a folder without -r, and after rm -r it is gone.')}
<p>Look at the two refusals. <code>rmdir trash</code> fails because the folder is not empty. <code>rm trash</code> fails because it is a folder. These are two safety nets, and both have held. Only <code>rm -r</code> goes through them. If you use these three in this order, first the careful one, then the brutal one only when the careful one has explained why it does not want to, then hardly anything can happen to you.</p>
{steps('A safe deleting routine', [
    'Run <code>ls</code> with exactly the same pattern first, for example <code>ls *.log</code>, and read the list.',
    'Press Up, change ls to rm, and check that nothing else changed.',
    'Prefer a specific path to a wildcard, and never type a lonely * or / with -r.',
    'Use <code>rm -i</code> or move things to a trash folder while you learn.',
    'Keep backups. They are the only real undo.'])}
<p>The best habit in this list costs three seconds. Before you delete with a pattern, type the same pattern with <code>ls</code> first. <code>ls *.log</code>, look, then arrow up, replace <code>ls</code> with <code>rm</code>. In this way you see beforehand what it will hit. A surgeon marks the place with a pen before he cuts.</p>
{note('GNU rm refuses rm -r / and needs --no-preserve-root to do it (protection added in coreutils 6.4, 2006). But it will happily delete everything with rm -rf ~/* or with a typo such as a space in rm -rf ./ folder. There is no protection for those.', 'warn')}
<p>It is worth understanding why the command line has no basket at all. The basket on the desktop is not a property of the disk. It is a folder like any other, and the desktop program moves the file there instead of deleting it. <code>rm</code> belongs to a time in which a disk held two megabytes and every deleted file really was supposed to make room. And in scripts a basket would be a nuisance, because it would fill up night after night without anybody looking inside. So the shell trusts you. In exchange you have to be trustworthy.</p>
<h3>A second example: one space</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Varberg Oskar looks after the website of a sailing school. He wants to delete the old pictures. They lie in the folder <code>old-pictures</code>, and their names begin with <code>boat</code>. He wants to type <code>rm boat*</code>. He types <code>rm boat *</code>.</p>
<p>One space too many. The shell sees two things: the word <code>boat</code>, and a star that stands alone. A file called boat does not exist, and there is a message about it. The star stands for everything in the folder. Three hundred pictures are gone, including the new ones that had been put there on Monday.</p>
<p>He notices it in the same second. There is a copy from the previous night. After twenty minutes everything is there again, except for the pictures from Monday, which the photographer sends once more.</p>
<p>Afterwards Oskar changes two things. For patterns he first uses <code>ls</code>. And he no longer deletes at once. He moves things into a folder called <code>to-delete</code>, waits a week, and then empties it. So he has built himself a waste paper basket. It costs nothing, and since then it has helped him twice.</p>
''', kw=['rm', 'rm -r', 'rm -f', 'rm -i', 'rmdir', 'no recycle bin', 'preserve-root', 'safe delete'])

K.lesson('glob', 'Wildcards and braces: many files at once', f'''
<h3>The sheepdog and the whistle</h3>
<p>A shepherd does not call three hundred sheep by name. He whistles, and the dog knows: all those on the slope on the left. One whistle, a hundred animals.</p>
<p>On the command line, characters such as <code>*</code> are the whistle. You do not describe one file, you describe what they look like, and the shell collects all those that fit.</p>
{fxs(fx('*', 'any text, even none', '*.txt matches notes.txt and a.txt. * alone matches every name that does not start with a dot.', key=True),
     fx('?', 'exactly one character', 'photo?.jpg matches photo1.jpg but not photo10.jpg.'),
     fx('[abc] [a-z] [!a]', 'one character from a set', '[nf]* matches names starting with n or f. [!0-9]* names not starting with a digit.'),
     fx('{a,b} {1..5}', 'brace expansion, not a match', 'Makes words even if no file exists: mkdir day{1..3} makes day1 day2 day3.', key=True))}
<p>Three characters look for something that exists. The star stands for any text whatsoever, including none. The question mark stands for exactly one character. The square brackets stand for one character out of a selection. The curly brackets are different, and we will come to them in a moment.</p>
<p>There is one point that must be understood precisely, because so much follows from it. It is the shell that replaces the star, and not the command. If you type <code>cp *.txt backup/</code>, then <code>cp</code> never sees a star. The shell looks into the folder first, finds three files, and writes their names in its place. Only then does it start <code>cp</code>, with four finished names. That is why patterns work with every command in the same way, even with those that were invented yesterday. And it explains Oskar&rsquo;s accident: <code>rm</code> received a list with three hundred names and did what it was told.</p>
{play('lx-glob')}
<p>In the animation each file name is tested individually. Leave the list as it is and type <code>photo?.jpg</code>. Watch what happens with <code>photo10.jpg</code>. It does not fit, since between photo and the dot there are two characters and not one. Then type <code>*</code> by itself and look at <code>.bashrc</code>. The star does not catch hidden files. This is intended, so that you do not accidentally move your settings along with everything else.</p>
{run('Patterns, run for real', '''touch photo1.jpg photo2.jpg photo10.jpg
echo *.txt
echo photo?.jpg
echo photo*.jpg
echo [mn]*
mkdir -p week/{mon,tue,wed}
echo report-{2025..2026}.pdf
ls week''')}
<p>Here you see a trick that is worth copying: <code>echo</code> instead of a dangerous command. <code>echo</code> only says what it has been given. So the shell shows you what it makes out of the pattern, and nothing happens. If you are unsure, put <code>echo</code> in front.</p>
<p>Look at the order in the fourth line as well: photo1, photo10, photo2. The shell sorts letter by letter, like in a dictionary, and 1 comes before 2. That is why photographers write <code>photo01</code> and <code>photo02</code>. With a zero in front the order is right.</p>
<p>And now the curly brackets. <code>week/{{mon,tue,wed}}</code> does not look for anything. It makes words, whether there is a file of that name or not. <code>mkdir day{{1..3}}</code> becomes <code>mkdir day1 day2 day3</code>. You can remember the difference like this: the star asks the folder, the curly bracket asks nobody.</p>
<p>Two patterns can also be combined. <code>[a-m]*.txt</code> are all the text files whose name begins with a letter from the first half of the alphabet. <code>*2026*</code> is everything in whose name the year appears, no matter where. Read such patterns from left to right, one character after the other, and say in words what may stand at this place. If you can say it, you have understood it. If you cannot say it, neither can the person who will have to maintain your script.</p>
{note('If nothing matches, bash passes the pattern itself unchanged. rm *.bak in a folder with no .bak files gives "rm: cannot remove ’*.bak’: No such file or directory".', 'tip')}
{lab('Organise a messy folder', [
    ('Make a folder called <code>archive</code>.', 'mkdir archive', [{'exists': 'archive', 'type': 'd'}]),
    ('Make nested folders <code>work/2026/nov</code> in one command.', 'mkdir -p work/2026/nov', [{'exists': 'work/2026/nov', 'type': 'd'}]),
    ('Create an empty file <code>todo.txt</code>.', 'touch todo.txt', [{'exists': 'todo.txt', 'type': 'f'}]),
    ('Copy every .txt file into archive with one wildcard.', 'cp *.txt archive/', [{'exists': 'archive/notes.txt'}, {'exists': 'archive/fruits.txt'}, {'exists': 'archive/poem.txt'}]),
    ('Rename <code>todo.txt</code> to <code>tasks.txt</code>.', 'mv todo.txt tasks.txt', [{'exists': 'tasks.txt'}, {'gone': 'todo.txt'}]),
    ('Copy the whole logs folder into archive.', 'cp -r logs archive/', [{'exists': 'archive/logs/app.log'}]),
    ('Make three folders day1 day2 day3 with brace expansion.', 'mkdir day{1..3}', [{'exists': 'day1', 'type': 'd'}, {'exists': 'day3', 'type': 'd'}]),
    ('Remove the empty folder day2 with the safe command.', 'rmdir day2', [{'cmd': r'^\s*rmdir'}, {'gone': 'day2'}]),
    ('Delete the archive folder and everything in it.', 'rm -r archive', [{'gone': 'archive'}])])}
''', kw=['wildcards', 'globbing', '*', '?', '[abc]', 'brace expansion', '{1..5}', 'pattern', 'nullglob'])

K.lesson('levels', 'File operations from school to research', f'''
<h3>Crossing out a name</h3>
<p>What happens when you delete a file is different from what most people imagine. Think of a big storehouse with a list at the entrance. On the list stands: &ldquo;Shelf 814, letters from Aunt Mila&rdquo;. If you cross out the line, the letters are still lying on shelf 814. But nobody knows any more that they are there, and as soon as somebody needs space, they are cleared away.</p>
<p><code>rm</code> crosses out the line. That is why it is so quick. And that is why it is sometimes possible for specialists to recover something, if nobody has used the shelf since. Do not rely on it.</p>
<p>If somebody is sitting at shelf 814 at this moment and reading, the storehouse waits until they have finished. This leads to a puzzle that has already cost many people half a night.</p>
{ladder(
    '<p>mkdir makes a folder, touch makes an empty file, cp copies, mv moves or renames, and rm deletes for ever. A star in a name means "anything here", so *.jpg means every picture ending in .jpg.</p>',
    '<p>File management commands operate on paths. Globbing (*, ?, [...]) is performed by the shell, brace expansion generates words before globbing, and the command receives the resulting argument list. cp -a preserves metadata, mv within a filesystem is a rename, and rm unlinks names.</p>',
    '<p>rm calls unlink() or unlinkat(), which removes a directory entry. The data blocks are freed only when the inode link count reaches zero and no process holds the file open, which is why deleting a log that a program still writes does not free disk space. mv on one filesystem calls rename(), which is atomic: other processes see the old name or the new one, never a half state. Across filesystems mv falls back to copy plus unlink.</p>',
    '<p>Topics include atomic file replacement patterns (write a temp file, fsync, rename) used by databases and editors, crash consistency studies that showed many applications lose data on power failure (Pillai and others, OSDI 2014), copy on write filesystems (Btrfs, ZFS) with instant reflink copies via cp --reflink, and secure deletion, which is hard on SSDs because of wear levelling.</p>')}
{scene('a disk that stays full', '<p>An engineer deletes a 20 GB log file to free space, but df still shows the disk full. The web server still has the file open, so the kernel keeps the data until the server closes it. Restarting the service, or emptying the file with <code>: &gt; file</code> instead of deleting it, frees the space. You will meet this again in the inodes chapter.</p>')}
<h3>How careful programs save</h3>
<p>The knowledge about the list also helps in the other direction. Imagine a program that is writing a new version of your letter, and exactly in the middle the power fails. If it was overwriting the old file, you now have half a new one and no old one. So good programs do it like this: they write the new version into a separate file, wait until it is really on the disk, and then rename it to the old name. Renaming is one stroke on the list. Either it has happened or it has not. There is nothing in between. So you always have a whole letter, the old one or the new one.</p>
<h3>A wrong belief: with a backup I may be careless</h3>
<p>A backup is a net and not a floor. It is often a day old. It takes time to fetch something out of it. And many a backup has turned out to be empty when it was needed. In 2017 an engineer at the company GitLab, tired and late at night, deleted a folder with about 300 gigabytes on the wrong computer. Several of the backup procedures had not been working, and nobody had noticed. The company told the story openly, so that others could learn from it. The best safety is still the three seconds before Enter.</p>
<h3>What you should take with you</h3>
<ul><li><code>mkdir -p</code> makes a whole chain of folders. <code>touch</code> makes an empty file.</li><li><code>cp</code> copies, <code>mv</code> moves and renames. First where from, then where to. Both overwrite without asking.</li><li><code>rm</code> is a shredder. First <code>ls</code> with the same pattern, then <code>rm</code>.</li><li>The shell replaces the star before the command begins. With <code>echo</code> you can see what comes out.</li><li><code>*</code> and <code>?</code> look for files that exist, <code>{{ }}</code> makes words.</li></ul>
<p>Something for today: build the folders for your next real project in the practice shell with a single line, using <code>mkdir -p</code> and curly brackets. Then make five empty files in it, move two of them, rename one, and delete the rest, each time with <code>ls</code> in between. When you have finished, all of it was made without a mouse, and you will still know how to do it tomorrow.</p>
''', kw=['unlink', 'rename atomic', 'open file deleted', 'reflink', 'crash consistency', 'secure delete'])

K.quiz('e', 'Which command makes a new folder?', ['touch', 'mkdir', 'mkfile', 'cd'], 1, 'Make directory.', 'mkdir makes directories.')
K.quiz('e', 'How do you rename notes.txt to list.txt?', ['rename notes.txt list.txt', 'mv notes.txt list.txt', 'cp -r notes.txt list.txt', 'rn notes.txt list.txt'], 1, 'Renaming is moving.', 'mv OLD NEW renames a file in the same folder.')
K.quiz('e', 'What happens to a file deleted with rm?', ['It goes to the trash', 'It is gone, there is no undo', 'It is hidden', 'It moves to /tmp'], 1, 'No recycle bin.', 'rm removes the file for good.')
K.quiz('e', 'Which pattern matches every file ending in .log?', ['?.log', '*.log', '[log]', 'log*'], 1, 'Star means any text.', '*.log matches any name that ends with .log.')
K.quiz('m', 'mkdir a/b/c fails because a does not exist. What fixes it?', ['mkdir -r a/b/c', 'mkdir -p a/b/c', 'mkdir -f a/b/c', 'touch a/b/c'], 1, 'Parents.', '-p creates all missing parent folders.')
K.quiz('m', 'cp photos backup refuses and says -r was not specified, so it is omitting the directory. Why?', ['photos is a folder, so cp needs -r', 'backup is full', 'photos is empty', 'You need sudo'], 0, 'Folders need recursion.', 'Copying a folder needs cp -r (or -a).')
K.quiz('m', 'Which matches photo1.jpg but not photo10.jpg?', ['photo*.jpg', 'photo?.jpg', 'photo[10].jpg', 'photo.jpg'], 1, 'One character exactly.', '? stands for exactly one character.')
K.quiz('m', 'rmdir old says "Directory not empty". What is the safe next step?', ['rm -rf / ', 'Look inside with ls old, then decide', 'Reboot', 'chmod 777 old'], 1, 'Look before you delete.', 'Check the contents before using rm -r.')
K.quiz('m', 'What does mkdir {jan,feb,mar} create?', ['One folder named {jan,feb,mar}', 'Three folders jan, feb and mar', 'Nothing', 'Files'], 1, 'Brace expansion makes words.', 'The shell expands it to mkdir jan feb mar.')
K.quiz('h', 'Who expands *.txt into file names?', ['The cp command', 'The shell, before the command starts', 'The kernel', 'The terminal'], 1, 'Same for every command.', 'Globbing is done by the shell, the command only sees the list.')
K.quiz('h', 'Why does moving a 50 GB folder within one disk finish instantly?', ['It is compressed', 'mv only changes directory entries (a rename), no data is copied', 'It runs in the background', 'It deletes the data'], 1, 'Names, not bytes.', 'On the same filesystem mv uses rename().')
K.quiz('h', 'How do you delete a file named -f?', ['rm -f', 'rm -- -f or rm ./-f', 'rm "-f"', 'You cannot'], 1, 'Stop option parsing.', '-- ends options, and ./-f is a path that does not start with a dash.')
K.quiz('x', 'You delete a big log file but df shows no free space gained. Most likely cause?', ['df is slow', 'A running process still has the file open, so its blocks are not freed', 'The file was a link', 'rm failed silently'], 1, 'Open files keep data alive.', 'Space is freed when the last name is gone and no process holds it open.')

K.calc('e', 'mkdir day{1..7} makes how many folders?', '7', 'Count from 1 to 7.', ['Brace range 1..7.', 'Words: day1 to day7.', eq('7 folders')], check=7)
K.calc('e', 'A folder has photo1.jpg to photo12.jpg. How many does photo?.jpg match?', '9', 'One character after photo.', ['photo?.jpg needs exactly one character.', 'photo1 to photo9 have one digit.', eq('9 matches (photo10 to photo12 have two digits)')], check=9)
K.calc('m', 'mkdir -p y{2025,2026}/m{01..12} makes how many month folders?', '24', 'Two years times twelve months.', ['Years: 2.', 'Months per year: 12.', eq('2 × 12 = 24 month folders (plus the 2 year folders)')], check=24)
K.calc('m', 'touch {a,b,c}{1,2,3}.txt creates how many files?', '9', 'Braces multiply.', ['First braces: 3 choices.', 'Second braces: 3 choices.', eq('3 × 3 = 9 files, a1.txt to c3.txt')], check=9)
K.calc('m', 'You copy a 700 MB folder to another disk that reads and writes at 140 MB/s. About how many seconds does it take?', '5', 'Size over speed.', ['Size: 700 MB.', 'Speed: 140 MB per second.', eq('700 ÷ 140 = 5 seconds')], check=5)
K.calc('h', 'A folder holds 40 files. 25 end in .jpg and 6 of those start with a dot. How many does ls *.jpg list?', '19', 'A star skips hidden names.', ['.jpg names: 25.', 'Hidden ones are skipped by *: 6.', eq('25 − 6 = 19')], check=19)

K.must('Make', 'mkdir (with -p for parents) makes folders. touch makes empty files or updates times.')
K.must('Copy and move', 'cp copies, cp -r or -a for folders. mv moves and renames. Both overwrite silently, use -i or -n.')
K.must('Delete', 'rm deletes for good, rm -r for folders, rmdir only empty folders. List first, then delete.')
K.must('Globs', '* any text, ? one character, [abc] one from a set. The shell expands them. * skips hidden names.')
K.must('Braces', '{a,b} and {1..5} make words even without files: mkdir day{1..3}.')

T = K.topic(
    slug='manage-files', topic='manage-files',
    step=(2, 'Files and folders', 'lx-basics-2', 'The single file tree, paths, making, copying, moving and deleting files and folders, wildcards, and reading files.', 'Beginner'),
    title='Working with files and folders', short='Files and folders', badge='2.2', minutes=35, added='2026-11-23',
    lead='Make, copy, move, rename and delete files and folders, handle many files at once with wildcards and braces, and build the habits that stop you deleting the wrong thing.',
    desc='mkdir and mkdir -p, touch, file naming rules, cp, cp -r and cp -a, mv for moving and renaming, rm, rm -r, rm -i and rmdir, why there is no undo, globbing with * ? and [ ], brace expansion, and what happens inside the kernel.',
    summary='mkdir, touch, cp, mv, rm and rmdir, safe deleting, wildcards and brace expansion.',
    keywords=['mkdir', 'touch', 'cp', 'mv', 'rm', 'rmdir', 'rename', 'wildcards', 'glob', 'brace expansion', 'delete files'],
    recap='<p>mkdir -p, touch, cp -r, mv and rm -r cover daily file work. Wildcards and braces handle many names at once. rm has no undo, so list first.</p>')
