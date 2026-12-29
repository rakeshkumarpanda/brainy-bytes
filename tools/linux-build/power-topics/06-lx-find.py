# Power tools 3.1: finding files. find with -name -iname -type -size -mtime -mmin -newer -perm -user -empty -maxdepth,
# operators ! -o ( ) and -prune, actions -print -print0 -exec ; and + -delete, xargs -n -I -0 -P -r, locate and
# updatedb, which, type, command -v. Sources: GNU findutils manual (find, xargs, locate), find(1), xargs(1),
# plocate(1) and updatedb(8), bash(1) type builtin, POSIX command -v.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('find', 'find: search the tree by name, type, size and age', f'''
<h3>Looking for the key in the whole house</h3>
<p>You have lost the key to the cellar. You could open every drawer that you happen to think of. Or you do it systematically: begin at the front door, go into every room, in every room into every cupboard, in every cupboard into every drawer. With every object you ask yourself the same questions. Is it a key. Is it small. Is it made of brass. If all the answers are yes, you hold it up.</p>
<p><code>find</code> does exactly that. You tell it where it is to begin and what it is to look out for, and it goes through the entire tree, folder by folder, down to the very last one.</p>
{cmdtable([
    ("find . -name '*.txt'", 'Names matching a pattern (quote it!)', "find ~ -name '*.pdf'"),
    ("find . -iname 'readme*'", 'Same, ignoring case', "find . -iname '*.JPG'"),
    ('find . -type f', 'Only regular files (d folders, l symbolic links)', 'find /etc -type d'),
    ('find . -size +100M', 'Bigger than 100 MiB (- smaller, k M G units, c bytes)', 'find / -size +1G'),
    ('find . -mtime -7', 'Content changed less than 7 days ago (+7 more than 7)', 'find logs -mtime +30'),
    ('find . -mmin -10', 'Changed in the last 10 minutes', 'find /tmp -mmin -10'),
    ('find . -newer FILE', 'Changed more recently than FILE', 'find . -newer build.log'),
    ('find . -empty', 'Empty files and folders', 'find . -type d -empty'),
    ('find . -user NAME', 'Owned by a user (-group for a group)', 'find /home -user asha'),
    ('find . -perm -u+x', 'Mode includes these bits (-perm 644 exact)', 'find . -perm -o+w'),
    ('find . -maxdepth 1', 'Do not go deeper than one level', 'find . -maxdepth 2 -type d')])}
<p>The order is always the same: first the place, then the questions. <code>find . -name '*.txt'</code> means: begin here, and hold up everything whose name ends with .txt. The dot is the folder in which you are standing.</p>
<p>It is worth separating three tools neatly from one another, because beginners mix them up. <code>ls</code> shows you what is in one room. <code>find</code> goes through the entire house and looks at the outside of things: name, size, age, owner. <code>grep -r</code> also goes through the entire house, but opens every book and reads what is inside. So if you know what the file was called, take find. If you only remember a sentence from it, take grep.</p>
{play('lx-find')}
<p>The animation shows the walk. You see the order in which find goes from room to room, and at every entry you see how the questions are asked one after another. As soon as one is answered with no, it does not ask the others any more. This is not only fun to look at. It also explains why find can be quick.</p>
{run('Searching the home folder', """find . -name '*.txt' | sort
find . -type d | sort
find logs -type f | sort
find . -maxdepth 1 -type f -name '*.csv'
find . -empty
find . -iname 'NOTES*'
find /etc -maxdepth 1 -name 'host*' | sort""", note='find visits entries in the order the file system stores them, which is not alphabetical, so these lines pipe the result through sort. -empty finds the empty projects folder.')}
<p><code>-type d</code> finds only folders, <code>-type f</code> only ordinary files. <code>-maxdepth 1</code> means: do not go down the stairs, stay on this floor. <code>-empty</code> finds what is empty, and here that is the folder <code>projects</code>. And <code>-iname</code> does not care whether it is written in capitals or small letters. With this last one, &ldquo;I do not know exactly how it was written&rdquo; is not a problem any more.</p>
<p>By the way, every example has a <code>sort</code> behind it. find reports things in the order in which it comes across them, and the file system does not keep them in alphabetical order. If you do not need an order, leave it out.</p>
{note('Always quote the pattern: find . -name "*.txt". Without quotes the shell expands *.txt in the current folder first, and find then searches for those exact names only.', 'warn')}
<p>This warning deserves an explanation, since the mistake is so treacherous. You type <code>find . -name *.txt</code> without quotation marks. The shell sees the star first and replaces it with the matching files in your current folder. If there is exactly one, <code>notes.txt</code>, find receives the order: look for things called notes.txt. It does that, finds one, and is satisfied. You think there is only one text file in the whole tree. No error message, no hint. If there are several, you at least get a strange error. If there is none, it happens to work. So the same line behaves in three different ways, depending on what is lying around. With quotation marks it always behaves in the same way.</p>
''', kw=['find', 'find -name', 'find -type', 'find -size', 'find -mtime', 'find -mmin', 'find -newer', 'find -empty', 'find -perm', 'find -user', 'maxdepth'])

K.lesson('combine', 'Combining tests: and, or, not, prune', f'''
<h3>&ldquo;Red and small, but not from the kitchen&rdquo;</h3>
<p>You may ask several questions. If you simply write them one after another, all must be answered with yes. This is the normal case and reads naturally: <code>find . -type f -name '*.log' -size +10M</code> is &ldquo;a file, whose name ends in .log, larger than 10 megabytes&rdquo;.</p>
<p>For &ldquo;or&rdquo; there is <code>-o</code>, for &ldquo;not&rdquo; there is the exclamation mark. And if you mix the two, you need brackets.</p>
{table(['Expression', 'Meaning'], [
    ["<code>-type f -name '*.log'</code>", 'files AND named *.log'],
    ["<code>-name '*.jpg' -o -name '*.png'</code>", 'named *.jpg OR *.png'],
    ["<code>! -name '*.txt'</code> or <code>-not -name '*.txt'</code>", 'NOT named *.txt'],
    ["<code>-type f \\( -name '*.jpg' -o -name '*.png' \\)</code>", 'files that are jpg or png (the brackets group the or)'],
    ["<code>-path ./node_modules -prune -o -type f -print</code>", 'skip a whole folder, list the files everywhere else']])}
{run('Combined expressions', """find . -type f \\( -name '*.jpg' -o -name '*.png' \\) | sort
find . -type f ! -name '*.txt' | sort
find . -path ./logs -prune -o -type f -print | sort
find . -type f -size -1k -name '*.log' | sort""", note='-prune stops find from going into ./logs, and -print is then needed so that only the -o part prints. -size -1k means "rounded up to whole KiB, less than 1", which only empty files pass, so the last command prints nothing even though app.log is tiny.')}
<p>With the first command look closely at the brackets and at the backslashes in front of them. Brackets have a meaning of their own for the shell. The backslash says to it: this is not for you, pass it on. The spaces around them are needed too.</p>
{note('The and binds tighter than the or. find . -name "*.jpg" -o -name "*.png" -type f means jpg files of any type, or png files that are regular files. Use parentheses whenever you mix -o with other tests.', 'tip')}
<p>Why the brackets matter is shown by an example from the kitchen. &ldquo;Bring me apples or pears from the cellar.&rdquo; Does &ldquo;from the cellar&rdquo; apply to both or only to the pears? Between people you ask. A computer has a rule, and the rule is: &ldquo;and&rdquo; binds more tightly than &ldquo;or&rdquo;. So without brackets the pears must come from the cellar, and the apples may come from anywhere. If you mean both, say so with brackets.</p>
<p><code>-prune</code> is a word from the garden. It means to cut off. In the third example find does not go into the folder <code>logs</code> at all. That is something different from going through it and then throwing the results away. With a large folder, such as <code>node_modules</code> with a hundred thousand small files, the difference is between half a second and half a minute.</p>
<p>The last command in the box is an instructive disappointment. It is supposed to find small log files, &ldquo;smaller than 1 kilobyte&rdquo;. <code>app.log</code> has a few hundred bytes. And nothing comes out. The reason: find rounds up to whole kilobytes. A file with 300 bytes counts as 1. And 1 is not less than 1. Only an empty file has 0. If you mean bytes, write a <code>c</code> behind the number, <code>-size -1000c</code>. The lesson from it is not this single rule, which you will forget. It is the habit of first trying out a search with something of which you know that it must be found.</p>
<h3>Asking about age</h3>
<p>With <code>-mtime</code> you ask when something was last changed, counted in days. <code>-mtime -7</code> means less than seven days ago. <code>-mtime +30</code> means more than thirty. The minus is &ldquo;less than&rdquo; and the plus &ldquo;more than&rdquo;, and that applies to <code>-size</code> as well. Without a sign it means exactly, and that is hardly ever what you want.</p>
<p>There are also the minutes, <code>-mmin -10</code>, and they are a good friend in one particular situation. Something on your computer has just changed, and you do not know what. Perhaps you ticked a box in a program and would like to know in which file this is recorded. <code>find ~ -mmin -2 -type f</code> shows everything that has been written in the last two minutes. It is like looking for footprints in fresh snow.</p>
''', kw=['find -o', 'find !', 'find -not', 'parentheses', 'find -prune', 'and or not', 'operator precedence'])

K.lesson('act', 'Doing something with the results: -exec, -delete and xargs', f'''
<h3>Not only find it but do something with it</h3>
<p>Finding is seldom the goal. You want to delete the old files, copy the pictures, count the lines. For this find can carry out a command for each find.</p>
{cmdtable([
    ('find ... -exec CMD {} \\;', 'Run CMD once for each file, {} is the file name', "find . -name '*.sh' -exec chmod +x {} \\;"),
    ('find ... -exec CMD {} +', 'Run CMD once with many file names at the end (faster)', "find logs -name '*.log' -exec wc -l {} +"),
    ('find ... -delete', 'Delete every match (test without -delete first!)', "find /tmp -name '*.tmp' -mtime +7 -delete"),
    ('find ... -print0 | xargs -0 CMD', 'Pass names safely, even with spaces or newlines in them', "find . -name '*.log' -print0 | xargs -0 ls -l"),
    ('CMD | xargs CMD2', 'Turn input words into arguments of CMD2', 'echo a b c | xargs mkdir'),
    ('xargs -n 1', 'Use one argument per run', 'cat urls.txt | xargs -n 1 echo get'),
    ('xargs -I{} CMD {}', 'Put each input line where {} is', "ls *.jpg | xargs -I{} cp {} backup/{}"),
    ('xargs -P 4', 'Run up to 4 commands at the same time', "find . -name '*.png' | xargs -P 4 -n 1 optipng")])}
{run('Acting on matches', """find . -name '*.sh' -exec ls -l {} \\;
find logs -name '*.log' -exec wc -l {} + | sort -n
find . -name '*.txt' | sort | xargs wc -l
echo mon tue wed | xargs -n 1 echo day
ls logs | xargs -I{} echo "found {}"
mkdir -p tmp/a && touch tmp/a/x.tmp tmp/y.tmp
find tmp -name '*.tmp' | sort
find tmp -name '*.tmp' -delete
find tmp | sort""", note='With + find collects names and runs wc once, which also prints a total. -delete removed both .tmp files, and the folders stay.')}
<p>In <code>-exec ls -l {{}} \\;</code> the two curly brackets stand for &ldquo;the thing that you have just found&rdquo;. The backslash with the semicolon says &ldquo;here the command is over&rdquo;. It looks odd, and you will get used to it.</p>
<p>Now the difference between <code>\\;</code> and <code>+</code>. It is the difference between going to the letter box with every single letter and putting all of them in one bag. With <code>\\;</code> a new program is started for every find. For ten files that does not matter. With ten thousand you wait for minutes. With <code>+</code> find collects as many names as fit and starts the program once. In the second command you can see it from the &ldquo;total&rdquo; at the end: wc was called once with both files, otherwise it would have had nothing to add up.</p>
<h3>The carrier called xargs</h3>
<p><code>xargs</code> does the same thing from the other side. It reads names from its input and hangs them on the end of a command. Some commands, such as <code>rm</code> or <code>wc</code>, do not want to receive names through the pipe but as arguments. xargs is the carrier in between. It takes what comes out of the pipe and hands it over in the form that is wanted.</p>
<p>With <code>-n 1</code> it hands over the names one by one. With <code>-I{{}}</code> you say where the name is to be put. And with <code>-P 4</code> it lets four at a time work beside one another, which with pictures that have to be made smaller really does take only a quarter of the time.</p>
<p>There is a trap here that has already cost people their data. xargs separates at spaces. A file called <code>my holiday.txt</code> arrives as two, <code>my</code> and <code>holiday.txt</code>. If the command is <code>rm</code> and there happens to be a file called <code>my</code>, it is gone. The remedy is a pair of options: <code>find ... -print0 | xargs -0 ...</code>. Now the names are separated by a character that can never occur in a file name, the null byte. Get used to it as you get used to a seat belt. You do not consider before every trip whether you need it today.</p>
{steps('A safe routine for -delete and -exec rm', [
    'Run the find command with no action and read the list.',
    'Add the action only when the list is exactly what you want to remove.',
    'Keep -delete at the end: placed first, find -delete -name x deletes everything it visits.',
    'For names that may contain spaces, use -print0 with xargs -0, or -exec ... + instead of a plain pipe.'])}
<p>Please take the third step literally. <code>-delete</code> is treated like a question that is always answered with yes and does its work in the process. Questions are asked from left to right. If it stands at the front, find deletes first and asks about the name afterwards. There are reports by people who lost their entire home folder in this way, and the only thing that was wrong was the order of two words.</p>
{lab('Find and act', [
    ('Find every file in your home folder whose name ends with <code>.log</code>.', "find . -name '*.log'", [{'cmd': r'find'}, {'out': './logs/app.log'}, {'out': './logs/old.log'}]),
    ('List only the folders under your home folder.', 'find . -type d', [{'cmd': r'-type\s+d'}, {'out': '^\\.\\n\\./logs'}]),
    ('Find empty files or folders.', 'find . -empty', [{'cmd': r'-empty'}, {'out': '^\\./projects$'}]),
    ('Find the pictures: files named *.jpg or *.png, using -o.', "find . -name '*.jpg' -o -name '*.png'", [{'cmd': r'-o'}, {'out': 'beach\\.jpg'}, {'out': 'cat\\.png'}]),
    ('Count the lines of every .log file in <code>logs</code> with one wc run (-exec ... +).', "find logs -name '*.log' -exec wc -l {} +", [{'cmd': r'-exec\s+wc\s+-l\s+\{\}\s*\+'}, {'out': '8 total'}]),
    ('Make <code>scripts/hello.sh</code> executable by running chmod through find -exec.', "find scripts -name '*.sh' -exec chmod u+x {} \\;", [{'mode': ['scripts/hello.sh', '744']}]),
    ('Pipe the names of the .txt files into xargs to count their lines.', "find . -name '*.txt' | xargs wc -l", [{'cmd': r'\|\s*xargs'}, {'out': 'total'}])])}
<h3>A second example: forty thousand pictures from the bird house</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A nature reserve in the south of Moravia has nesting boxes with cameras. Every movement gives a picture, and after two years there are 41,000 files in folders by date. The disk is full. Alžběta is supposed to make room, but the pictures that show a hatching must stay, and those have been given names with <code>hatch</code> in them.</p>
<p>She starts with a question that changes nothing: <code>find box* -type f -size -20k | wc -l</code>. How many are smaller than 20 kilobytes. Such pictures are almost completely black, taken at night when a moth flew past. There are 26,300. She looks at ten of them picked at random. All of them are black.</p>
<p>Next: <code>find box* -type f -size -20k -mtime +90 ! -name '*hatch*'</code>. Small, older than three months, and not marked. She pipes that to <code>less</code> and scrolls through it. Among them are files called <code>index.txt</code>. They are small and old too, and are not pictures at all. They contain the notes of the ranger. So she adds <code>-name '*.jpg'</code>, looks again, and now the list is right.</p>
<p>Only now does she put <code>-delete</code> at the end. The disk is a third empty. The command took four seconds. The looking took twenty minutes, and in these twenty minutes the notes of the ranger were saved.</p>
''', kw=['find -exec', '{} \\;', '{} +', 'find -delete', 'xargs', 'xargs -n', 'xargs -I', 'xargs -0', 'print0', 'xargs -P', 'parallel'])

K.lesson('locate', 'Faster lookups: locate, which and type', f'''
<h3>The card index at the entrance</h3>
<p>Walking through the whole library to find a book takes a while. That is why at the entrance there is a card index. You look it up there and know the shelf in a few seconds. But the card index knows only what somebody has entered in it. A book that arrived this morning is not in there yet, and one that was stolen yesterday is still in it.</p>
<p><code>find</code> walks through the library. <code>locate</code> looks in the card index.</p>
{cmdtable([
    ('locate NAME', 'Every path containing NAME, from the database', 'locate sshd_config'),
    ('locate -i NAME', 'Ignore case', 'locate -i readme'),
    ('sudo updatedb', 'Rebuild the database now', 'sudo updatedb'),
    ('which CMD', 'Which program file runs for CMD, using PATH', 'which python3'),
    ('type CMD', 'Bash: is CMD an alias, a function, a builtin or a file', 'type cd ls'),
    ('command -v CMD', 'Portable test that CMD exists, good in scripts', 'command -v git || echo "no git"')])}
{sample('locate in action', 'locate sshd_config', """/etc/ssh/sshd_config
/etc/ssh/sshd_config.d
/usr/share/doc/openssh-server/examples/sshd_config""", note='Paths depend on what is installed. If locate is missing, install it with sudo apt install plocate.')}
<p>Once a day a small helper goes through the disk and writes down all the names. So when you search for something with locate, you get an answer before you have lifted your finger from the key. If it does not find a file that you made an hour ago, that is not an error. Either you wait, or you bring the index up to date yourself with <code>sudo updatedb</code>.</p>
<p>For everyday life this results in a simple rule. &ldquo;Where on this computer was that configuration file again?&rdquo; Take locate. &ldquo;Which files in this folder are older than a month?&rdquo; Take find, since the index knows only names and no ages.</p>
<h3>And where is the program itself</h3>
<p>Sometimes you are not looking for a file but for a command. Why is an old version starting although you have installed the new one. Then you want to know which file is behind the word that you type.</p>
{run('Which program runs', """which ls bash
type cd
type ls
command -v grep
command -v notarealcommand || echo "not installed\"""", note='cd is built into bash, so there is no file for it. type ls may show an alias on systems that set one in ~/.bashrc, this build shell has none.')}
<p><code>type</code> is the most honest of the three, because it asks the shell itself. It also tells you if something is not a file at all, as with <code>cd</code>, which is built into the shell, or if there is an alias behind it. <code>which</code> only looks through the folders on the search path. <code>command -v</code> is the form for scripts, since it works in every shell. The last line in the box shows a pattern that you will meet in many scripts: if a program does not exist, say so clearly, instead of failing later at some strange place.</p>
''', kw=['locate', 'plocate', 'updatedb', 'which', 'type', 'command -v', 'PATH lookup', 'builtin'])

K.lesson('levels', 'Finding files from school to research', f'''
<h3>Why the same search is quicker the second time</h3>
<p>If you run a large find twice in a row, the second time is often ten times as fast. The tree has not become smaller. During the first run the kernel had to fetch every folder from the disk, and because it had free memory, it kept them there. The second time it only has to look in its memory. It is like going through the house once and remembering which cupboards are empty. If you compare how fast two commands are, you therefore have to run both of them several times. Otherwise the second one always wins, no matter which it is.</p>
{ladder(
    '<p>find searches folders for files by name, type, size or age, and can run a command on each one. locate is faster because it searches a list made earlier. which shows where a command lives.</p>',
    '<p>find evaluates a boolean expression of tests, operators and actions for each directory entry in a depth first walk. -exec {{}} + batches arguments like xargs, -print0 and xargs -0 use NUL separators. locate trades freshness for speed with a periodically built index.</p>',
    '<p>GNU find walks the tree with the fts library, reading directory entries with getdents64() and calling stat (or using the d_type field to skip stat) only when a test needs metadata, which makes -name searches fast. xargs keeps each command line below the limit given by sysconf(_SC_ARG_MAX), minus the size of the environment, which is why it splits huge lists into several runs. plocate uses a posting list index with compression and io_uring to answer queries in milliseconds.</p>',
    '<p>File search at scale moves to indexes: desktop search engines (Spotlight, Tracker, Windows Search) watch the file system with inotify or similar events and update a full text index. Research on file system metadata search (for example Spyglass, FAST 2009, and GUFI from Los Alamos) builds indexes that answer find style questions over billions of files on supercomputer storage in seconds.</p>')}
{scene('the full disk at night', '<p>A database server runs out of space. The engineer runs <code>sudo find / -xdev -type f -size +1G -exec ls -lh {{}} + 2&gt;/dev/null</code> and spots a 40 GB core dump in /var/crash from a crashed program. After checking it is not needed, <code>sudo find /var/crash -name "*.crash" -mtime +7 -delete</code> frees the space, and a ticket is opened to fix the crash.</p>')}
<p>In this story there are two details that show experience. <code>-xdev</code> means: stay on this one disk, and do not climb over into others that are hung in somewhere. If a disk is full, only what lies on it is interesting. And <code>2&gt;/dev/null</code> throws away the messages about folders that one may not look into. You know this from the chapter on redirection, and here you see a case in which the hole in the ground is the right place.</p>
<h3>A wrong belief: find is slow and complicated, so I will use the file manager</h3>
<p>The search in the file manager is good if you know the name and want one file. As soon as your question has two parts, it becomes difficult: older than a month and larger than 100 megabytes and not in the backup folder. And nothing can be done with the result except click on it. find&rsquo;s strength is not that it finds. Its strength is that you can put the question together freely and that the answer can go on, into a pipe, into a script, into a job that runs every Sunday.</p>
<p>There is also a modern relative, <code>fd</code>, which many people like. It is quicker to type, leaves out hidden files and those that Git ignores, and puts colours in. If it is installed, use it happily for your own searches. But find is on every machine, including the one on which something is wrong at three in the morning and on which you may not install anything.</p>
<h3>What you should take with you</h3>
<ul><li><code>find WHERE QUESTIONS</code> goes through the entire tree. Name, type, size and age are the usual questions.</li><li>Always put patterns in quotation marks, otherwise the shell answers them first.</li><li>Questions one after another mean &ldquo;and&rdquo;. For <code>-o</code> use brackets.</li><li>First look at the list, then add the action. <code>-delete</code> belongs right at the end.</li><li>For names with spaces: <code>-print0</code> together with <code>xargs -0</code>.</li><li><code>locate</code> is a card index from last night. It is quick, but not up to date.</li></ul>
<p>Something for today: find out which five files in your home folder are the largest. Start with <code>find ~ -type f -size +50M</code>, and then think about how you could get the sizes with it and sort them. There is a hint in the last lesson of the chapter on pipes: <code>sort -h</code>. Most people find something in the process that they had forgotten for years, and that they no longer need.</p>
''', kw=['fts', 'getdents', 'd_type', 'ARG_MAX', 'plocate', 'io_uring', 'inotify', 'metadata index', 'GUFI'])

K.quiz('e', 'Which command finds all files named report.pdf under your home folder?', ['grep report.pdf ~', "find ~ -name 'report.pdf'", 'ls -R report.pdf', 'locate -r ~'], 1, 'Search names.', 'find searches the tree by name.')
K.quiz('e', 'Which test limits find to regular files?', ['-type d', '-type f', '-file', '-regular'], 1, 'f for file.', '-type f selects regular files.')
K.quiz('e', 'Why put the pattern in quotes: find . -name "*.txt"?', ['Quotes make find faster', 'So the shell does not expand *.txt before find runs', 'Quotes are required for every option', 'To ignore case'], 1, 'Who expands the star.', 'Unquoted, the shell would replace *.txt with names in the current folder.')
K.quiz('e', 'What does find . -mtime +30 select?', ['Files changed in the last 30 days', 'Files changed more than 30 days ago', 'Files bigger than 30 MB', 'Files with 30 lines'], 1, 'Plus means more.', '+30 means more than 30 days.')
K.quiz('m', 'Which runs wc -l once with all matching files?', ["find . -name '*.log' -exec wc -l {} (the per-file ending)", "find . -name '*.log' -exec wc -l {} +", "find . -name '*.log' | wc -l", "find . -wc"], 1, 'Plus batches.', '-exec ... + collects many names into one run.')
K.quiz('m', 'Which finds jpg or png files only, not folders?', ["find . -type f -name '*.jpg' -o -name '*.png'", "find . -type f '(' -name '*.jpg' -o -name '*.png' ')'", "find . -name '*.jpg,*.png'", "find . -type jpg,png"], 1, 'Group the or.', 'Without brackets, -type f only applies to the jpg part.')
K.quiz('m', 'What does find . -path ./node_modules -prune -o -type f -print do?', ['Deletes node_modules', 'Lists files everywhere except inside ./node_modules', 'Lists only node_modules', 'Fails'], 1, 'Prune skips.', '-prune stops find from descending into that folder.')
K.quiz('m', 'Why use find -print0 | xargs -0 instead of find | xargs?', ['It is shorter', 'File names with spaces or newlines are passed safely', 'It runs as root', 'It sorts the names'], 1, 'NUL separators.', 'A NUL byte cannot appear in a file name, so it is a safe separator.')
K.quiz('m', 'locate does not find a file you created a minute ago. Why?', ['locate is broken', 'Its database was built before the file existed, run sudo updatedb', 'The file is hidden', 'locate only searches /etc'], 1, 'Indexed search.', 'locate reads a database that is refreshed periodically.')
K.quiz('h', 'Which command tells you whether ls is an alias, a builtin or a program?', ['which ls', 'type ls', 'whereis ls', 'file ls'], 1, 'Bash knows its aliases.', 'type reports aliases, functions, builtins and files.')
K.quiz('h', 'find / -name "*.conf" prints many "Permission denied" lines. How do you hide them?', ['find / -name "*.conf" 2> /dev/null', 'find / -name "*.conf" > /dev/null', 'find -q /', 'sudo find -silent'], 0, 'Errors are stream 2.', 'Redirect stderr to /dev/null.')
K.quiz('h', 'What does find . -size -1k match?', ['Files under 1024 bytes', 'Only empty files, because sizes are rounded up to whole KiB', 'Files over 1 KiB', 'Nothing ever'], 1, 'Rounding up.', 'A 300 byte file counts as 1k, which is not less than 1.')
K.quiz('x', 'Why does xargs sometimes run the command several times for one input list?', ['A bug', 'To keep each command line below the kernel limit ARG_MAX', 'To use more CPUs by default', 'Because of -0'], 1, 'Argument length limit.', 'xargs splits arguments so execve does not fail with "Argument list too long".')

K.calc('e', 'find . -mtime -7 runs on Friday. Files changed on which earlier day still match: 5 days ago (1) or 9 days ago (0)?', '1', 'Less than 7 days.', ['-7 means less than 7 days ago.', '5 days is less than 7.', eq('1 (yes)')], check=1)
K.calc('e', 'find runs -exec rm {} with the per-file ending (backslash semicolon) on 250 files. How many times does rm start?', '250', 'The per-file ending runs once per file', ['The per-file ending runs the command for each match.', 'Matches: 250.', eq('250 runs')], check=250)
K.calc('m', 'xargs -n 50 receives 1230 file names. How many times does it run the command?', '25', 'Divide and round up.', ['1230 ÷ 50 = 24.6.', 'A partial group still needs a run.', eq('25 runs')], check=25)
K.calc('m', 'A file is 2,500,000 bytes. With -size in M units (1 MiB = 1,048,576 bytes, rounded up), what size does find use?', '3', 'Round up.', ['2,500,000 ÷ 1,048,576 ≈ 2.38.', 'find rounds up to whole units.', eq('3 (so -size -3M does not match it)')], check=3)
K.calc('m', 'A tree has 12 folders with 40 files each. find . -type f prints how many lines?', '480', 'Files per folder times folders.', ['Folders: 12.', 'Files each: 40.', eq('12 × 40 = 480')], check=480)
K.calc('h', 'xargs -P 4 runs jobs that take 3 seconds each. About how many seconds for 20 jobs?', '15', 'Four at a time.', ['20 jobs ÷ 4 at once = 5 rounds.', 'Each round takes 3 seconds.', eq('5 × 3 = 15 seconds')], check=15)

K.must('find', 'find WHERE TESTS. -name (quote it), -iname, -type f/d/l, -size +100M, -mtime -7, -mmin, -empty, -user, -perm, -maxdepth.')
K.must('Logic', 'Tests side by side mean and. -o is or, ! is not, quoted brackets group, and binds tighter than or. -prune skips a folder.')
K.must('Actions', '-exec cmd {} with the backslash semicolon ending runs per file, -exec cmd {} + in batches, -delete (preview first, keep it last).')
K.must('xargs', 'Turns input into arguments. -n count, -I{} placement, -0 with find -print0 for safe names, -P parallel.')
K.must('Lookups', 'locate uses a daily database (sudo updatedb to refresh). which, type and command -v tell what a command name runs.')

T = K.topic(
    slug='find-files', topic='find-files',
    step=(3, 'Finding and packing files', 'lx-power-3', 'Search the file tree with find and xargs, and bundle and compress files with tar, gzip, xz and zip.', 'Intermediate'),
    title='Finding files: find, xargs and locate', short='find and xargs', badge='3.1', minutes=45, added='2026-11-23',
    lead='Search the whole file tree by name, type, size, age and owner, combine tests with and, or and not, act on the results safely with -exec and xargs, and use locate, which and type for quick lookups.',
    desc='find tests (-name -iname -type -size -mtime -mmin -newer -empty -user -perm -maxdepth), operators and grouping, -prune, actions (-exec per file and with +, -delete, -print0), xargs with -n -I -0 -P, locate and updatedb, which, type and command -v, and how find and xargs work inside.',
    summary='find by name, type, size and age, -o and -prune, -exec and -delete, xargs, locate and which.',
    keywords=['find', 'xargs', 'locate', 'find -exec', 'find -name', 'find -size', 'find -mtime', 'print0', 'which', 'type', 'search files'],
    recap='<p>find walks a tree and tests every entry. Combine tests with ! -o and brackets, skip folders with -prune, act with -exec or -delete, pass names to xargs safely with -print0 and -0.</p>')
