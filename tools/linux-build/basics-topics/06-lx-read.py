# Foundations 2.3: reading and inspecting files. cat, tac, less, head, tail (-n, -n +N, -f, -F), wc, nl, file, stat,
# diff, cmp, od. Sources: GNU coreutils manual (cat, tac, head, tail, wc, nl, stat, od), less(1) by Mark Nudelman,
# file(1) and magic(5), GNU diffutils manual (diff normal format, cmp).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('cat', 'Printing a whole file: cat and friends', f'''
<h3>Emptying the letter box</h3>
<p>You come home, open the letter box, and take everything out at once. With three letters that is just right. You see at a glance what there is. If somebody has thrown in the complete advertising of the whole street, you are standing there with an armful of paper and see only the top sheet.</p>
<p><code>cat</code> empties the letter box. It pours out a file onto the screen, from the first line to the last, without a pause. For short files there is nothing better. For long ones you need something else, and that comes in the next lesson.</p>
{cmdtable([
    ('cat FILE', 'Print the whole file', 'cat notes.txt'),
    ('cat A B', 'Print A, then B, joined', 'cat notes.txt poem.txt'),
    ('cat -n FILE', 'Number every line', 'cat -n poem.txt'),
    ('cat -A FILE', 'Show hidden characters: $ marks a line end, ^I marks a tab', 'cat -A notes.txt'),
    ('tac FILE', 'Print the lines in reverse order, last line first', 'tac poem.txt'),
    ('nl FILE', 'Number the lines that are not empty', 'nl poem.txt')])}
<p>The name has nothing to do with the animal. It comes from concatenate, which means joining things end to end. That was its original job: put two files one behind the other and make one out of them. That you can also use it to look at a single one was the simplest case of this. Ken Thompson wrote it for the very first Unix in 1971, and it has hardly changed since.</p>
{run('Reading the starting files', """cat notes.txt
cat -n poem.txt
tac poem.txt
cat notes.txt poem.txt""")}
<p>The first command shows the notes. The second numbers the lines of the poem. This is useful when somebody says on the telephone: &ldquo;The mistake is in line 3.&rdquo; The third reads the file from the back to the front. And its name is a little joke: <code>tac</code> is <code>cat</code> written backwards. The last one shows what it was built for. Two files, one behind the other, without a gap. Nothing in the output tells you where the one ends and the other begins. So <code>cat</code> does not add anything of its own.</p>
<h3>Ink that you cannot see</h3>
<p>Now to something that costs beginners entire evenings. There are characters in a file that nobody can see. A space at the end of a line. A tab instead of eight spaces. On the screen they look like nothing. To a program they are as real as a letter.</p>
{run('Seeing the invisible', """printf 'one\\ttwo\\nthree  \\n' > odd.txt
cat odd.txt
cat -A odd.txt""", note='The file holds a tab and two spaces at the end of a line. On screen they look the same as ordinary spaces, but cat -A shows the tab as ^I and puts a $ where each line ends, so the two trailing spaces become visible.')}
<p>Compare the two outputs. In the first everything looks tidy. In the second <code>cat -A</code> shows what is really there. <code>^I</code> is a tab. <code>$</code> marks the end of every line. In the last line there are two spaces before the <code>$</code>, and you had no chance of noticing them.</p>
<p>And one warning. Do not pour out files of which you do not know what they are. A picture or a program contains characters that mean something to the terminal, and afterwards the window may show only strange signs instead of letters. Nothing is broken. Type <code>reset</code>, even if you cannot see it, and press Enter. It is better to ask first with <code>file</code> what it is. That comes in the last but one lesson.</p>
<p>This is important in settings files. Some of them distinguish between a tab and spaces, and one wrong character is enough for a program not to start. If a line looks right and is nevertheless refused, look at it with <code>cat -A</code> before you begin to doubt yourself.</p>
{note('cat is fine for short files. For a file with thousands of lines the text flies past and only the end stays on screen. Use less for that, as the next lesson shows.', 'tip')}
''', kw=['cat', 'concatenate', 'cat -n', 'cat -A', 'tac', 'nl', 'print file', 'hidden characters'])

K.lesson('less', 'Reading long files page by page: less', f'''
<h3>Turning pages instead of pouring out</h3>
<p>With a thick novel you do not tear out all the pages and lay them on the floor. You open it, read a page, and turn over. You can turn back. You can look at the end. And if you want to find a place, you leaf through until a certain name appears.</p>
<p><code>less</code> is reading like this. It shows one screen full and then waits. It never changes the file, so nothing can happen. And it opens a file with five gigabytes as quickly as one with five lines, because it fetches only the page that you are looking at.</p>
{cmdtable([
    ('Space or f', 'Next page', 'Space'),
    ('b', 'Back one page', 'b'),
    ('Down or j, Up or k', 'One line down or up', 'j'),
    ('g and G', 'Jump to the first line, or to the last line', 'G'),
    ('/word', 'Search forwards for word', '/ERROR'),
    ('?word', 'Search backwards', '?login'),
    ('n and N', 'Next match, previous match', 'n'),
    ('F', 'Follow the end of a growing file, like tail -f (Ctrl+C stops following)', 'F'),
    ('h', 'Help screen with every key', 'h'),
    ('q', 'Quit and go back to the prompt', 'q')], head=('Key inside less', 'What it does', 'Example'))}
<p>You already know these keys. The manual from the last but one chapter is shown by <code>less</code>. So everything you have practised there works here too. Space for the next page, <code>/</code> for searching, <code>n</code> for the next match, <code>q</code> for the end.</p>
<p>Two keys are particularly useful with logs. <code>G</code> jumps to the end, and in a log the newest is at the end. From there you search backwards with <code>?</code>. &ldquo;What was the last error?&rdquo; is therefore three steps: open, <code>G</code>, <code>?ERROR</code>. If you want to stay at the end and wait for something new to arrive, press <code>F</code>. Ctrl C stops the waiting.</p>
{cmdtable([
    ('less FILE', 'Open a file', 'less logs/app.log'),
    ('less -N FILE', 'Show line numbers', 'less -N poem.txt'),
    ('less -S FILE', 'Chop long lines instead of wrapping them, scroll sideways with the arrow keys', 'less -S marks.csv'),
    ('less +G FILE', 'Open the file at its end', 'less +G logs/app.log'),
    ('less -i FILE', 'Searches ignore upper and lower case, unless the search has capitals', 'less -i logs/app.log')])}
<p>The option <code>-S</code> helps with wide tables. Normally a line that is too long is continued on the next one, and then nothing stands under anything any more. With <code>-S</code> it is cut off at the edge, and with the arrow keys you push the window to the side.</p>
{sample('A screen of less', 'less /var/log/syslog', """Nov 23 09:00:00 brainy systemd[1]: Started Daily apt download activities.
Nov 23 09:00:02 brainy CRON[812]: (root) CMD (run-parts /etc/cron.hourly)
Nov 23 09:00:05 brainy kernel: [  412.118230] usb 1-1: new high-speed USB device
...
/var/log/syslog lines 1-40/1832 2%""", note='The last line shows the file name, which lines are on screen and how far through the file you are. Press q to leave.')}
<p>Look at the last line in the picture. It tells you which file you are in, which lines you are seeing, and how far you have got. 2 per cent of 1,832 lines. With this you decide whether reading makes sense or whether you had better search.</p>
<p>The strange name has a story. There was an older program called <code>more</code>, which showed a page and then asked &ldquo;more?&rdquo;. It could only go forwards. In 1983 Mark Nudelman began to write one that could also go backwards. He called it less, after the saying that less is more.</p>
{note('When the output of less goes to a pipe or a file instead of a screen, less behaves like cat and copies everything. The man command uses less to show manual pages, so the same keys work there.', 'tip')}
''', kw=['less', 'pager', 'more', 'search in file', '/pattern', 'less -N', 'less -S', 'less F follow'])

K.lesson('headtail', 'The start and the end: head and tail', f'''
<h3>The first and the last page</h3>
<p>If you want to know whether a letter is important, you read the first lines. If you want to know how a long discussion ended, you read the last ones. Hardly ever do you need the middle.</p>
<p><code>head</code> shows the beginning of a file, <code>tail</code> the end. Without any further information it is ten lines. With <code>-n</code> you say how many.</p>
{fxs(fx('head -n N', 'first N lines', 'head -n 3 logs/app.log shows the oldest three log lines.', key=True),
     fx('tail -n N', 'last N lines', 'tail -n 2 logs/app.log shows the two newest entries.', key=True),
     fx('tail -n +N', 'from line N to the end', 'tail -n +2 marks.csv skips the header line of a CSV file.'),
     fx('tail -f', 'keep watching', 'Prints new lines as they are added, until you press Ctrl+C.'))}
<p>At the third line in this box it is worth taking a pencil. <code>tail -n 2</code> means: the last two lines. <code>tail -n +2</code> means: from line 2 onwards to the end. One plus sign, and out of &ldquo;two from the back&rdquo; comes &ldquo;everything except the first&rdquo;. This is needed all the time, because tables nearly always begin with a line of headings, and for calculating you do not want it.</p>
{play('lx-headtail')}
<p>Work with the animation until this difference is clear. Choose <code>tail -n N</code> with a small number and look at which lines light up. Then switch to <code>tail -n +N</code> with the same number. If you can say beforehand which lines will light up, you have it.</p>
{run('head and tail, run for real', """head -n 3 logs/app.log
tail -n 2 logs/app.log
tail -n +2 marks.csv
head -c 8 notes.txt; echo
head -n 2 notes.txt poem.txt""", note='With more than one file, head prints a ==> name <== line before each one. head -c counts bytes instead of lines, and the echo only adds the missing line end.')}
<p>Compare the third command with the file as you know it. <code>marks.csv</code> begins with a line that says name, subject, mark. In the output it is missing. Asha is the first. This is <code>+2</code>.</p>
<p>In the last command <code>head</code> has two files, and it writes a small sign between them, <code>==&gt; notes.txt &lt;==</code>, so that you know which is which. <code>cat</code> had not done that. Each of these tools has its own idea of its job.</p>
<p>The two can also be put together. You want to see lines 41 to 50 of a long file. First you take the first fifty, and of these the last ten: <code>head -n 50 app.log | tail -n 10</code>. The vertical line hands on the result of the first command to the second. Work it out with your fingers: lines 1 to 50 remain, and the last ten of them are 41 to 50. Such small calculations are a good exercise, because they show that you can put together what you need from two simple things.</p>
<h3>Watching while it happens</h3>
<p>The most popular use of <code>tail</code> is a different one. With <code>-f</code>, for &ldquo;follow&rdquo;, it does not stop at the end. It stays there and waits. As soon as somebody writes a new line, it appears.</p>
{sample('Watching a live log', 'tail -f /var/log/nginx/access.log', """203.0.113.7 - - [23/Nov/2026:09:31:02 +0000] "GET / HTTP/1.1" 200 612 "-" "Mozilla/5.0"
203.0.113.7 - - [23/Nov/2026:09:31:02 +0000] "GET /style.css HTTP/1.1" 200 1048 "-" "Mozilla/5.0"
198.51.100.23 - - [23/Nov/2026:09:31:09 +0000] "GET /login HTTP/1.1" 200 2210 "-" "curl/8.5.0"
^C""", note='Each time someone opens a page, a new line appears. Ctrl+C stops watching. The addresses come from the ranges reserved for examples.')}
<p>That is as if you were sitting at a window and looking at the street. Somebody opens a page on the website, and a line appears. If you have changed something in a program, you leave this window open beside it, click once, and see at once whether an error message comes.</p>
{note('Logs are often rotated: app.log is renamed to app.log.1 and a new app.log starts. tail -f keeps reading the old renamed file and goes quiet. tail -F follows the name, notices the new file and continues with it.', 'warn')}
<p>The difference between <code>-f</code> and <code>-F</code> in this note sounds pedantic until you have experienced it once. At night the full log is put aside under a new name, and an empty one is begun. With <code>-f</code> you go on staring at the old one, in which nothing happens any more. It is as if the shop had moved and you were still watching the empty window. With <code>-F</code> you follow the name, and so you move along with it.</p>
{lab('Read the server log', [
    ('Print the whole of <code>notes.txt</code>.', 'cat notes.txt', [{'cmd': r'^\s*cat\s+notes\.txt\s*$'}]),
    ('Show the first 3 lines of <code>logs/app.log</code>.', 'head -n 3 logs/app.log', [{'cmd': r'^\s*head\s+(-n\s*3|-3)\s+logs/app\.log'}, {'out': 'server started'}]),
    ('Show only the last line of <code>logs/app.log</code>.', 'tail -n 1 logs/app.log', [{'cmd': r'^\s*tail\s+(-n\s*1|-1)\s+logs/app\.log'}, {'out': 'backup finished'}]),
    ('Print <code>marks.csv</code> without its header line.', 'tail -n +2 marks.csv', [{'cmd': r'^\s*tail\s+-n\s*\+2\s+marks\.csv'}, {'out': 'Asha,maths,91'}]),
    ('Count the lines of <code>fruits.txt</code>.', 'wc -l fruits.txt', [{'cmd': r'^\s*wc\s+-l\s+fruits\.txt'}, {'out': '8 fruits.txt'}]),
    ('Print <code>poem.txt</code> with line numbers.', 'cat -n poem.txt', [{'cmd': r'^\s*(cat\s+-n|nl)\s+poem\.txt'}, {'out': '4\tLike a diamond'}]),
    ('Print <code>poem.txt</code> upside down, last line first.', 'tac poem.txt', [{'cmd': r'^\s*tac\s+poem\.txt'}])])}
''', kw=['head', 'tail', 'head -n', 'tail -n', 'tail -n +2', 'tail -f', 'tail -F', 'log rotation', 'first lines', 'last lines'])

K.lesson('inspect', 'Measuring and comparing files: wc, file, stat, diff', f'''
<h3>Four people look at a parcel</h3>
<p>A parcel is lying on the table. The first person counts what is in it. The second shakes it, sniffs at it and says what it is. The third looks at the label: weight, sender, date. The fourth has a second parcel beside it and says how the two differ.</p>
<p>These are the four tools of this lesson: <code>wc</code> counts, <code>file</code> guesses the contents, <code>stat</code> reads the label, <code>diff</code> compares.</p>
{cmdtable([
    ('wc FILE', 'Count lines, words and bytes', 'wc logs/app.log'),
    ('wc -l FILE', 'Count lines only', 'wc -l fruits.txt'),
    ('file FILE', 'Guess what kind of data a file holds by reading its first bytes', 'file scripts/hello.sh'),
    ('stat FILE', 'Show size, owner, permissions, inode and times', 'stat notes.txt'),
    ('diff A B', 'Show the lines that differ between two text files', 'diff old.txt new.txt'),
    ('cmp A B', 'Report the first byte where two files differ, works for any file', 'cmp a.bin b.bin'),
    ('od -c FILE', 'Dump every byte, with special characters spelled out', 'od -c notes.txt')])}
{run('Counting', """wc logs/app.log
wc -l fruits.txt poem.txt
wc -w poem.txt""", note='wc prints lines, then words, then bytes. A word is anything between spaces, tabs or line ends. With several files you also get a total line.')}
<p>Three numbers: 7 lines, 48 words, 332 characters in bytes. The name <code>wc</code> stands for &ldquo;word count&rdquo;. In practice you will nearly always use only the first number, with <code>-l</code>. How many users are there, how many errors were there today, how many files are lying here: everything that is a list with one thing per line can be counted with it.</p>
{run('What is inside, and its details', """file notes.txt logs scripts/hello.sh latest.log
stat notes.txt""", note='file never trusts the name. It reads the first bytes and compares them with a list of known signatures called magic numbers, for example every PNG image starts with the bytes 89 50 4E 47. stat shows the inode number and three times: Access (last read), Modify (content changed) and Change (details such as permissions changed). The Birth line appears only on file systems that record creation time.')}
<p><code>file</code> does not trust the name. On Windows the ending <code>.jpg</code> decides what a thing is. On Linux the ending is only decoration for human beings. <code>file</code> opens the thing and looks at the first few bytes, because most formats begin with a fixed identifying mark. If you rename a picture to <code>report.txt</code>, <code>file</code> will still say that it is a picture. It smells the parcel instead of reading what somebody has written on it.</p>
<p>With <code>stat</code> look at the three times. They have similar names, and hardly anybody can keep them apart. Modify is the time at which the content was changed. That is the one <code>ls -l</code> shows. Change is the time at which something on the label was changed, for example the owner. Access is the last time somebody read it. If somebody asks &ldquo;Who changed this file yesterday evening?&rdquo;, look at Modify first.</p>
{run('Spotting the difference', """printf 'milk\\neggs\\nbread\\n' > monday.txt
printf 'milk\\nbutter\\nbread\\njam\\n' > tuesday.txt
diff monday.txt tuesday.txt
diff -u monday.txt tuesday.txt
cmp monday.txt tuesday.txt""", note='In the normal format, 2c2 means line 2 changed into line 2, and 3a4 means a line was added after line 3. Lines starting with &lt; come from the first file and lines with &gt; from the second. The -u unified format with - and + is what Git and code review tools show.')}
<p>Two shopping lists, from Monday and from Tuesday. <code>diff</code> tells you only what is different. <code>2c2</code> means: line 2 was changed. <code>&lt;</code> shows the old one, <code>&gt;</code> the new one. <code>3a4</code> means: after line 3 something was added, and it became line 4. Between them there is nothing about milk and bread, because nothing has changed there.</p>
<p>The second form with <code>-u</code> you should be able to read fluently. Minus stands for gone, plus stands for new, and lines without a sign are only there so that you can find your way about. This form is shown by Git and by every tool with which programmers check each other&rsquo;s work.</p>
{run('Every single byte', """od -c notes.txt | head -n 3""", note='od shows that a line end is one byte, written <code>\\n</code>. Files from Windows often end lines with two bytes, carriage return then newline (<code>\\r\\n</code>), which is why some scripts break after a file is copied from Windows.')}
<p>This is the microscope. You will rarely need it. But look at the places marked <code>\\n</code>. They are the ends of the lines, and each is one character of its own. Files from Windows often have two there, <code>\\r\\n</code>. This is why a script that somebody has written on Windows sometimes fails on Linux with a message that makes no sense at all. When you see an <code>\\r</code> here, you have found the culprit.</p>
<p>With tools like these there is a rule on the size of what you compare. <code>diff</code> compares line by line, in the order in which they stand. If two lists contain the same names in a different order, it reports almost everything as different. So sort first and then compare. And with pictures, or other files that do not consist of lines, use <code>cmp</code>. It says at which byte the first difference is, or it says nothing at all. Silence means here, too: they are the same.</p>
<h3>A second example: the list with 412 or 413 names</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Haugesund Torunn organises a run around the harbour. Two people have put together the list of participants. Both say they have the same one. One counts 412 names, the other 413.</p>
<p>Torunn could put the lists side by side and compare them with a ruler. Instead she sorts both and lets them be compared: <code>diff list-a.txt list-b.txt</code>. Two lines come back. In one there is a &ldquo;Berit Aas&rdquo; that is missing in the other. And there is a second difference that nobody had suspected. One of the lists has &ldquo;Ole Moen&rdquo;, the other also has &ldquo;Ole Moen&rdquo;, and yet <code>diff</code> says that they are different.</p>
<p>She looks at the line with <code>cat -A</code>. In one there is a space behind the name. To the program that prints the start numbers these would have been two different people, and one Ole Moen would have received two numbers.</p>
<p>Two small tools, two minutes. The eye would hardly have found the first difference, and never the second.</p>
''', kw=['wc', 'wc -l', 'file', 'magic number', 'stat', 'inode', 'mtime', 'ctime', 'diff', 'diff -u', 'cmp', 'od', 'line endings'])

K.lesson('levels', 'Reading files from school to research', f'''
<h3>Reading the end of a very thick book</h3>
<p>How does <code>tail</code> manage to show the last five lines of a file with fifty gigabytes at once? If it began at the front, it would have to read for minutes. It does what you do with a book. It opens it at the back. Then it goes backwards block by block, counts the line ends, and stops as soon as it has enough. So it has read perhaps eight thousand characters and not fifty billion.</p>
<p>This is a thought that you can take with you far beyond this command. Before you do a big piece of work, ask whether you need all of it at all.</p>
{ladder(
    '<p>cat prints a file, less lets you scroll and search, head shows the start, tail shows the end, wc counts lines and words, and diff shows what changed between two versions.</p>',
    '<p>These tools read files as streams of bytes divided into lines by the newline character. head and tail select by line or byte count, tail -f polls or watches the file for growth, file identifies formats by magic numbers in magic(5), and diff computes a shortest edit script between two line sequences.</p>',
    '<p>cat loops over read() and write() system calls. GNU tail on a seekable file seeks near the end and reads backwards in blocks, so tail -n 5 on a 50 GB log is instant. On Linux tail -f uses inotify to sleep until the file changes. less keeps an index of line positions and reads only the regions it displays. GNU diff uses the O(ND) algorithm published by Eugene Myers in 1986, where D is the number of differences, so similar files are compared quickly.</p>',
    '<p>Research topics include diff algorithms that produce more readable results (patience and histogram diff in Git), structural diffs that compare syntax trees instead of lines, file type identification with machine learning when magic numbers are missing (Google Magika, 2024), and log analysis at scale, where systems such as the ELK stack index billions of lines that tail could never handle alone.</p>')}
{scene('the 3 a.m. incident', '<p>A shopping site starts failing at night. The on-call engineer logs in and runs <code>tail -n 50 /var/log/app/error.log</code> to see the latest errors, then <code>grep -c timeout</code> on the same file to count them, and finally <code>tail -F</code> to watch whether new errors keep coming after a restart. Every command here is in this chapter or the next one.</p>')}
<p>And there is a second trick inside <code>tail -F</code>. It could look every second whether something new has arrived, like a child on a car journey who keeps asking whether we are nearly there. Instead it asks the kernel to wake it when the file changes, and goes to sleep. The kernel has a bell for this which is called inotify. A program that is waiting should cost nothing while it waits. You will come across this principle again and again in Linux.</p>
<h3>A wrong belief: you have to open a file in order to see what is in it</h3>
<p>People who come from the desktop double click on a file, wait for a big program, scroll, and close it again. On the command line there is a quick question for each of these purposes. What is it: <code>file</code>. How long: <code>wc -l</code>. How does it begin: <code>head</code>. How does it end: <code>tail</code>. Has it changed: <code>diff</code>. Only when you really want to read do you open it, with <code>less</code>. After a week you will notice that you hardly open anything any more.</p>
<h3>What you should take with you</h3>
<ul><li><code>cat</code> for short files, <code>less</code> for long ones. <code>less</code> never changes anything.</li><li><code>head -n 3</code> the first three, <code>tail -n 3</code> the last three, <code>tail -n +2</code> everything except the heading.</li><li><code>tail -F</code> watches a log while it grows and follows it when it is changed over at night.</li><li><code>file</code> looks inside and does not trust the name. <code>diff</code> shows only the differences.</li><li>When something invisible is wrong, <code>cat -A</code> makes it visible.</li></ul>
<p>Something for today: take the file <code>logs/app.log</code> in the practice shell and answer four questions with one command each. How many lines does it have. What is the oldest entry. What is the newest one. Is there anything in it that you cannot see. After that you know the file better than somebody who has opened it in an editor and scrolled around in it.</p>
''', kw=['read system call', 'seek', 'inotify', 'Myers diff', 'patience diff', 'Magika', 'log analysis'])

K.quiz('e', 'Which command prints a whole short file to the screen?', ['cat', 'head', 'cd', 'mkdir'], 0, 'Concatenate.', 'cat prints whole files.')
K.quiz('e', 'How many lines does tail print when you give no number?', ['1', '5', '10', 'All of them'], 2, 'Same default as head.', 'head and tail both default to 10 lines.')
K.quiz('e', 'Which key quits less?', ['x', 'q', 'Esc', 'Ctrl+Q'], 1, 'Q for quit.', 'q leaves less and returns to the prompt.')
K.quiz('e', 'Which command counts the lines of a file?', ['wc -l', 'cat -l', 'count', 'nl -c'], 0, 'Word count with -l.', 'wc -l prints the number of lines.')
K.quiz('m', 'You want everything in data.csv except the first header line. Which command?', ['head -n 1 data.csv', 'tail -n +2 data.csv', 'tail -n 2 data.csv', 'cat -n data.csv'], 1, 'Start from line 2.', 'tail -n +2 starts at line 2 and prints to the end.')
K.quiz('m', 'Inside less, how do you search forwards for the word ERROR?', ['Type /ERROR and press Enter', 'Press s then ERROR', 'Ctrl+F ERROR', 'grep ERROR'], 0, 'Slash searches.', '/ starts a forward search, n jumps to the next match.')
K.quiz('m', 'file says holiday.txt is "JPEG image data". What does that tell you?', ['file is broken', 'The content is a JPEG picture, whatever the name says', 'The file is empty', 'It is a text file'], 1, 'file reads bytes, not names.', 'file checks magic numbers at the start of the content.')
K.quiz('m', 'diff prints 3a4 > jam. What happened?', ['Line 3 was deleted', 'A line "jam" was added after line 3, becoming line 4 of the second file', 'Line 4 changed', 'The files are equal'], 1, 'a means add.', 'In normal diff format, a is add, d is delete and c is change.')
K.quiz('m', 'Which command shows tabs as ^I and line ends as $?', ['cat -n', 'cat -A', 'less -S', 'tac'], 1, 'Show All.', 'cat -A makes invisible characters visible.')
K.quiz('h', 'A log is renamed every night and a new one is started. Which keeps following the new file?', ['tail -f', 'tail -F', 'less', 'head -f'], 1, 'Follow the name.', 'tail -F follows the file name and retries when the file is replaced.')
K.quiz('h', 'wc -l reports 0 for a file that clearly shows one line of text. Most likely reason?', ['The file is binary', 'The only line has no newline character at its end', 'wc is broken', 'The file is hidden'], 1, 'wc counts newlines.', 'wc -l counts newline characters, so a final line without one is not counted.')
K.quiz('h', 'Which stat time changes when you run chmod on a file, but not when you only read it?', ['Access', 'Modify', 'Change', 'Birth'], 2, 'Details, not content.', 'ctime (Change) records changes to the inode, such as permissions.')
K.quiz('x', 'Why is tail -n 5 on a 50 GB log almost instant?', ['It is cached', 'It seeks to the end and reads backwards in blocks until it finds 5 newlines', 'It reads in parallel', 'It only reads the first 5 lines'], 1, 'No need to read the beginning.', 'GNU tail seeks near the end of a regular file.')

K.calc('e', 'head -n 3 on a file of 20 lines, followed by tail -n 3 on the same file. How many lines are printed in total?', '6', 'Three from each end.', ['head gives 3 lines.', 'tail gives 3 lines.', eq('3 + 3 = 6 lines')], check=6)
K.calc('e', 'marks.csv has 7 lines including one header. How many lines does tail -n +2 marks.csv print?', '6', 'Every line except the first.', ['Total lines: 7.', 'Skip line 1.', eq('7 − 1 = 6 lines')], check=6)
K.calc('m', 'less shows 40 lines per screen. How many presses of Space take you from the first screen to the screen that shows line 200?', '4', 'Each press moves 40 lines.', ['Screen 1 shows lines 1 to 40.', 'After k presses you see lines 40k+1 to 40k+40.', 'Need 40k+40 ≥ 200, so k ≥ 4.', eq('4 presses (lines 161 to 200)')], check=4)
K.calc('m', 'A log grows by 12 lines per minute. tail -f has run for 15 minutes. How many new lines has it printed?', '180', 'Rate times time.', ['Rate: 12 lines per minute.', 'Time: 15 minutes.', eq('12 × 15 = 180 lines')], check=180)
K.calc('m', 'A text file has 4 lines of 9 characters each, plus a newline after every line. How many bytes does wc -c report?', '40', 'Count the newlines too.', ['Characters: 4 × 9 = 36.', 'Newlines: 4.', eq('36 + 4 = 40 bytes')], check=40)
K.calc('h', 'The same file is converted to Windows line ends, where each line ends with a carriage return byte plus the newline byte. How many bytes now?', '44', 'One extra byte per line.', ['Before: 40 bytes.', 'Each of the 4 lines gains one carriage return byte.', eq('40 + 4 = 44 bytes')], check=44)

K.must('cat and less', 'cat prints whole files (cat -n numbers lines, cat -A shows hidden characters). less pages through big files: Space, b, /word, n, q.')
K.must('head and tail', 'Both default to 10 lines. -n N chooses another number, tail -n +N starts at line N.')
K.must('Follow', 'tail -f watches a growing file. tail -F also survives log rotation. Ctrl+C stops.')
K.must('Measure', 'wc counts lines, words and bytes. wc -l counts newline characters. file reads magic numbers, not names. stat shows metadata.')
K.must('Compare', 'diff shows changed lines (c change, a add, d delete, or - and + with -u). cmp finds the first differing byte.')

T = K.topic(
    slug='read-files', topic='read-files',
    step=(2, 'Files and folders', 'lx-basics-2', 'The single file tree, paths, making, copying, moving and deleting files and folders, wildcards, and reading files.', 'Beginner'),
    title='Reading and inspecting files', short='Reading files', badge='2.3', minutes=30, added='2026-11-23',
    lead='Print short files, page through huge ones, grab the first or last lines, watch a live log, and measure and compare files like an engineer on call.',
    desc='cat, tac, nl and cat -A, less and its keys, head and tail with -n, -n +N, -f and -F, wc, file and magic numbers, stat and the three file times, diff and diff -u, cmp and od, and how tail and diff work inside.',
    summary='cat, less, head, tail -f, wc, file, stat and diff.',
    keywords=['cat', 'less', 'head', 'tail', 'tail -f', 'wc', 'file', 'stat', 'diff', 'read file', 'log file'],
    recap='<p>cat for short files, less for long ones, head and tail for the ends, tail -F for live logs, wc to count, file and stat for facts, and diff to compare.</p>')
