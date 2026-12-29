# Power tools 1.2: pipes and filters. The | operator, the Unix philosophy, sort, uniq, cut, tr, wc, head and tail in
# pipelines, exit status of a pipeline, PIPESTATUS and pipefail, SIGPIPE. Sources: bash(1) Pipelines, GNU coreutils
# manual (sort, uniq, cut, tr, wc), pipe(7) (65536 byte capacity since Linux 2.6.11), signal(7) SIGPIPE,
# M. D. McIlroy et al., "UNIX Time-Sharing System: Foreword", Bell System Technical Journal 57(6), 1978,
# J. Bentley, "Programming Pearls: A Literate Program", CACM 29(6), June 1986 (McIlroy's word count pipeline).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('pipe', 'The pipe: one command feeds the next', f'''
<h3>The bucket chain</h3>
<p>A barn is on fire, and the pond is a hundred metres away. If one person runs back and forth with a bucket, the barn will burn down. So the village forms a chain. The first scoops, the second passes on, the third passes on, the last pours. Nobody runs. Everybody makes one small movement, and nobody needs to know what the others are doing. And above all: all of them work at the same time. The first is already scooping the tenth bucket while the last is pouring out the second.</p>
<p>The vertical line <code>|</code> on the command line forms such a chain. It is called a pipe. It takes what the left command gives out, and hands it to the right one as input. In the last chapter you saw that every program has an opening for in and a chute for out. The pipe puts one under the other.</p>
{fxs(fx('A | B', 'pipe', 'The output of A becomes the input of B. Errors (stream 2) still go to the terminal.', key=True),
     fx('A | B | C | D', 'pipeline', 'Any number of commands. Each one does a small job.'),
     fx('A 2>&1 | B', 'errors too', 'Send stderr into the pipe as well. Bash also accepts A |& B.'))}
<p>Before 1973 this did not exist. If you wanted to sort something and then count it, you wrote the intermediate result into a file, then the next one, and at the end you deleted all of them. Doug McIlroy had been asking for years for programs to be joined together like garden hoses. One night Ken Thompson built it in, and the next day, people say, everybody in the building was making chains.</p>
{run('Your first pipelines', """ls /etc | head -n 5
cat fruits.txt | sort
sort fruits.txt | uniq
ls /usr/bin | wc -l""", note='ls /usr/bin | wc -l counts the programs in /usr/bin of the machine that built this page, so your number will differ.')}
<p>Read the last line aloud: &ldquo;List the programs, and count the lines.&rdquo; Two words that you already know, and together they are a new question. Nobody has ever written a command called &ldquo;how many programs are there&rdquo;. It is not needed.</p>
<p>The third block is worth a second look. <code>sort</code> puts the same names one beneath the other, and <code>uniq</code> then removes the repetitions. They are a couple, and the order is not a matter of taste. You will see why in the next lesson.</p>
{play('lx-pipe')}
<p>Let the chain in the animation run step by step. After each stage it shows what is in the bucket. This is also exactly the way in which you should build a chain yourself: never the whole line at once. First the first command, look at it. Arrow up, add <code>| sort</code>, look at it. Arrow up, add the next one. If something looks strange, you know at once which member of the chain it was.</p>
{note('A command that reads a file name never needs cat in front of it: sort fruits.txt does the same as cat fruits.txt | sort with one process less. cat is still handy to start a long pipeline in a readable way.', 'tip')}
''', kw=['pipe', '|', 'pipeline', 'stdout to stdin', 'Unix philosophy', 'McIlroy', '|&'])

K.lesson('sort', 'Sorting and counting: sort, uniq, wc', f'''
<h3>Books by height or by number</h3>
<p>If you put books on a shelf by height, volume 10 may stand beside volume 2. If you put them by number, it does not. Neither is wrong. You only have to say what you mean.</p>
{cmdtable([
    ('sort', 'Sort lines by text', 'sort names.txt'),
    ('sort -n', 'Sort by number, so 9 comes before 10', 'sort -n sizes.txt'),
    ('sort -r', 'Reverse the order', 'sort -rn scores.txt'),
    ('sort -t, -k3', 'Split fields at commas and sort by field 3', 'sort -t, -k3 -n marks.csv'),
    ('sort -u', 'Sort and keep one copy of each line', 'sort -u emails.txt'),
    ('sort -h', 'Sort human sizes like 2K, 15M, 1G (GNU)', 'du -sh * | sort -h'),
    ('uniq', 'Remove repeated lines that are next to each other', 'sort list | uniq'),
    ('uniq -c', 'Count each run of repeated lines', 'sort list | uniq -c'),
    ('uniq -d', 'Show only lines that appear more than once', 'sort list | uniq -d'),
    ('wc -l', 'Count lines', 'ls | wc -l')])}
{run('Text order and number order', """printf '10\\n9\\n100\\n25\\n' > nums.txt
sort nums.txt
sort -n nums.txt
sort -rn nums.txt""", note='Plain sort compares characters from the left, so "100" comes before "25" and "9" comes last. sort -n compares numbers.')}
<p>Look at the first output. 10, 100, 25, 9. That looks like a mistake and is not one. <code>sort</code> compares from the left, character by character, as in a telephone directory. The 1 comes before the 2, and the 2 before the 9. That 100 is larger than 25 it does not see, because it does not see any numbers at all. It sees characters. With <code>-n</code> you say: these are numbers.</p>
<p>This trap is well hidden. With the numbers 3, 5 and 8 both give the same result, and everything looks fine. Only when the first two digit number arrives does the order topple. If there are numbers in it, always write the <code>-n</code>.</p>
<p>There is a third order that few people know and that many need. If file names or versions contain numbers in the middle, for instance <code>photo2</code>, <code>photo10</code>, <code>photo9</code>, then neither of the two helps. The version sort <code>sort -V</code> reads the letters as letters and the numbers as numbers, and so puts 2, 9 and 10 in the order in which a person would put them. And for sizes with units, such as <code>4K</code>, <code>2M</code> and <code>1G</code>, there is <code>sort -h</code>, h for human. You will like it when you want to know which folder takes up the most space.</p>
<h3>The counting trick</h3>
<p>Now to one of the most useful chains in the whole of Linux. The question is: what occurs how often?</p>
{run('Counting things', """uniq fruits.txt
sort fruits.txt | uniq -c
sort fruits.txt | uniq -c | sort -rn | head -n 2
sort -t, -k3 -rn marks.csv | head -n 3""", note='uniq only removes repeats that sit next to each other, so on the unsorted file it removes nothing. Sort first. The last line sorts the CSV by its third field, the score.')}
<p>First <code>uniq</code> alone on the unsorted list. Nothing has disappeared, although apple occurs three times. <code>uniq</code> is a very short sighted clerk. It only compares each line with the one directly before it. If they are the same, it leaves out the second one. If there is something else in between, it does not notice anything.</p>
<p>So you first let the list be sorted. Now the three apples stand one beneath the other, and the short sighted clerk manages it. With <code>-c</code> it also writes down how many there were. Then sort again, this time by the number, with the largest on top: <code>sort -rn</code>. And of these the first ones: <code>head</code>.</p>
<p><code>sort | uniq -c | sort -rn | head</code>. Learn this chain like a rhyme. It answers a surprising number of questions. Which error occurs most often. Which visitor calls the most pages. Which word appears most often in a text. Which street has the most deliveries. All that changes is what you pour in at the front.</p>
<p>The last line of the box sorts a table by its third column. <code>-t,</code> says that the columns are separated by commas, and <code>-k3</code> that the third one counts.</p>
{note('sort uses the rules of your language setting (locale), which can put capitals and small letters together. Scripts that need the same order everywhere run LC_ALL=C sort, which compares plain byte values.', 'tip')}
''', kw=['sort', 'sort -n', 'sort -r', 'sort -k', 'sort -t', 'sort -u', 'sort -h', 'uniq', 'uniq -c', 'uniq -d', 'top N', 'locale'])

K.lesson('cut', 'Slicing and changing text: cut and tr', f'''
<h3>Scissors and a rubber stamp</h3>
<p>You have a list with name, street, town and telephone number, and you need only the names. You could copy them out. Or you take a pair of scissors and cut the sheet vertically.</p>
<p><code>cut</code> is the pair of scissors. With <code>-d</code> you say what the columns are separated by, with <code>-f</code> which one you want.</p>
<p><code>tr</code> is a stamp. It goes through the text character by character and replaces one with another, or deletes it. It knows nothing of words or lines. &ldquo;Every small letter becomes a capital letter.&rdquo; &ldquo;Delete all the vowels.&rdquo;</p>
{cmdtable([
    ('cut -d, -f1', 'Field 1 of comma separated lines', 'cut -d, -f1 marks.csv'),
    ('cut -d: -f1,7', 'Fields 1 and 7, separated by colons', 'cut -d: -f1,7 /etc/passwd'),
    ('cut -c1-8', 'Characters 1 to 8 of each line', 'cut -c1-10 app.log'),
    ('tr a-z A-Z', 'Translate characters: small letters to capitals', 'tr a-z A-Z < poem.txt'),
    ("tr -d '0-9'", 'Delete every digit', "tr -d '0-9' < file"),
    ("tr -s ' '", 'Squeeze runs of spaces into one', "tr -s ' ' < file"),
    ("tr ' ' '\\n'", 'Turn spaces into newlines, one word per line', "tr ' ' '\\n' < poem.txt")])}
{run('Columns and characters', """cut -d, -f1 marks.csv
cut -d, -f1 marks.csv | tail -n +2 | sort -u
cut -d: -f1,7 /etc/passwd | head -n 3
cut -c12-19 logs/app.log | head -n 3
tr a-z A-Z < notes.txt
tr -d aeiou < notes.txt""", note='tail -n +2 drops the header line before counting names. In /etc/passwd field 1 is the user name and field 7 the login shell.')}
<p>The second chain is a nice little thought in four steps. Take the first column. Leave out the heading. Sort. Each name only once. <code>sort -u</code> does the last two in one go. What comes out is the list of the pupils, although it stands nowhere in the file. It was only hidden in it.</p>
<p>In <code>/etc/passwd</code> the columns are separated by colons. Field 1 is the name, field 7 the shell. In this way you can see at a glance who can sign in at all. Those with <code>nologin</code> are not people but services.</p>
{run('Word frequency in one line', """tr ' ' '\\n' < poem.txt | tr A-Z a-z | sort | uniq -c | sort -rn | head -n 3""", note='Split into words, make them lower case, sort, count, sort by count, keep the top three.')}
<p>This line deserves a minute. The poem goes in. <code>tr</code> replaces each space with a line break, so now every word stands on its own line. The second <code>tr</code> makes everything small, so that Twinkle and twinkle are the same. Then comes the rhyme from the last lesson. You have just written a program for analysing texts, in one line, from parts of which each is fifty years old.</p>
<p>In the 1980s Doug McIlroy answered a famous programmer in a journal in this way. The other had solved precisely this task in an elegant program with many pages. McIlroy admired it, and then showed a pipeline with six commands. Both were right. But one of them was finished after two minutes.</p>
{note('cut uses exactly one character as the separator. Columns separated by several spaces, as in ps or ls -l output, need squeezing with tr -s first, or awk, which is covered two chapters later.', 'warn')}
<h3>A second example: the lost umbrellas</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the lost property office of a bus company in the north of Spain Nerea types into a table what has been found: date, line, object. After a year there are 3,100 rows. Her boss asks: &ldquo;On which line do people leave the most umbrellas?&rdquo;</p>
<p>She does not open a spreadsheet. She thinks of the bucket chain and builds it up member by member.</p>
<p><code>grep umbrella found.csv</code> gives her only the umbrellas, 412 lines. She looks: yes, they are umbrellas. She adds <code>| cut -d, -f2</code>. Now there are only the numbers of the lines. She adds <code>| sort | uniq -c</code>. A little table, how often each line. And finally <code>| sort -rn | head -n 3</code>. Line 7 with 96, line 2 with 61, line 12 with 44.</p>
<p>This took her three minutes, and most of that was looking. She writes the line down in a text file. The next year, when the boss asks again, it takes four seconds.</p>
<p>One more thing about her way of working is worth copying. At the second step she did not simply believe the numbers. She counted: the sum of all lines in the little table had to be 412 again, since that was the number of umbrellas. It was 409. Three rows had no line filled in, and the drivers had left the field empty. For her question that did not matter. But she knew it, and could say so when the boss asked. A chain gives you an answer quickly, and just as quickly it gives you a wrong one, if the data has holes. Counting at the beginning and at the end costs ten seconds.</p>
<p>There is a small second part of the story. Line 7 passes the hospital. People come out relieved or sad, and in either case they do not think of their umbrella. The company has put up a sign at the stop. The number had only been the beginning of the question.</p>
''', kw=['cut', 'cut -d', 'cut -f', 'cut -c', 'tr', 'tr -d', 'tr -s', 'columns', 'word frequency', 'Knuth McIlroy'])

K.lesson('status', 'Did the pipeline work: exit status and pipefail', f'''
<h3>The quiet nod</h3>
<p>You ask a colleague to post a letter. He comes back. You do not ask him to tell you everything. You look at him, and he nods. If he shakes his head, you ask.</p>
<p>Each command on Linux gives you such a nod when it has finished. It is a number from 0 to 255 and is called the exit status. <code>0</code> means: all right. Everything else means: something was wrong. You do not see it. You can ask for it with <code>$?</code>.</p>
<p>At first it seems strange that zero is supposed to be good. But there is only one way for something to succeed and many ways for it to fail. So the one zero is kept for success, and the other 255 numbers are free for the reasons.</p>
{cmdtable([
    ('echo $?', 'Status of the last command or pipeline', 'ls nothere; echo $?'),
    ('echo ${PIPESTATUS[@]}', 'Bash: the status of every command in the last pipeline', 'false | true; echo ${PIPESTATUS[@]}'),
    ('set -o pipefail', 'The pipeline fails if any command in it fails', 'set -o pipefail'),
    ('A && B', 'Run B only if A succeeded', 'mkdir out && cd out'),
    ('A || B', 'Run B only if A failed', 'cd out || echo "no folder"')])}
<p>With <code>&amp;&amp;</code> and <code>||</code> you react to the nod. <code>mkdir out &amp;&amp; cd out</code> means: only if the first worked, do the second. <code>cd out || echo "could not enter"</code> means: only if it did not work, say this. Between them they are a small &ldquo;if&rdquo; in the middle of the line.</p>
<p>A few numbers have a fixed meaning, and it pays to recognise them. <code>127</code> means that the shell did not find the command at all, so usually a typing error. <code>126</code> means that it was found but may not be run. <code>130</code> means that somebody pressed Ctrl+C. And <code>grep</code> uses the number in a clever way: 0 means found, 1 means nothing found, 2 means a real error. So a 1 from grep is not a breakdown. It is an answer. Remember this when a script stops for no apparent reason at a place where grep simply had nothing to report.</p>
<h3>The chain that kept something quiet</h3>
<p>Now back to the bucket chain, for there is a hole in it. If the first person has no water and hands on empty buckets, the last one still empties them carefully. If you ask the last one whether everything went well, they say: &ldquo;I have poured everything that I received.&rdquo;</p>
{run('Hidden failures', """cat nothere | sort
echo "status: $?"
cat nothere | sort
echo "every part: ${PIPESTATUS[@]}"
set -o pipefail
cat nothere | sort
echo "with pipefail: $?"
mkdir -p out && echo "made out"
cd nothere || echo "could not enter"
yes | head -n 3""", note='Without pipefail the pipeline reports 0 because sort succeeded, even though cat failed with status 1. yes prints y for ever, but stops quietly once head has its three lines, because writing to a closed pipe ends it with the signal SIGPIPE.')}
<p>Look at the first case. The file <code>nothere</code> does not exist. <code>cat</code> complains and fails. But <code>sort</code> received nothing, sorted it, and was satisfied. The status of the whole chain is 0. The nod of the last one counts, and the first is not asked.</p>
<p>In a script that runs alone at night this is dangerous. The backup reports success and has saved nothing. There are two remedies. <code>PIPESTATUS</code> shows the nod of every member. And with <code>set -o pipefail</code> the chain only counts as successful if everybody nodded. In every serious script this is one of the first lines.</p>
<p>The last command in the box shows something nice. <code>yes</code> writes y without end. By itself it would never stop. But <code>head</code> takes three lines and goes home. When <code>yes</code> then wants to hand over the fourth, there is nobody there any more. The kernel tells it so, and it stops too. A chain therefore ends as soon as the last person has enough. That is why you may even look at the first ten lines of a gigantic file without having to wait for the rest.</p>
{lab('Build data pipelines', [
    ('Show the fruits in sorted order.', 'sort fruits.txt', [{'cmd': r'sort'}, {'out': '^apple\\napple\\napple\\nbanana'}]),
    ('Count how many times each fruit appears (sort, then uniq -c).', 'sort fruits.txt | uniq -c', [{'cmd': r'sort.*\|\s*uniq\s+-c'}, {'out': '3 apple'}]),
    ('Show only the single most common fruit with its count.', 'sort fruits.txt | uniq -c | sort -rn | head -n 1', [{'cmd': r'uniq\s+-c.*\|\s*sort\s+-(rn|nr).*\|\s*head'}, {'out': '^\\s*3 apple\\s*$'}]),
    ('List each student name in <code>marks.csv</code> once, without the header.', 'cut -d, -f1 marks.csv | tail -n +2 | sort -u', [{'cmd': r'cut'}, {'out': '^Asha\\nJohn\\nMeera\\nRavi$'}]),
    ('Count the number of different subjects in <code>marks.csv</code>.', 'cut -d, -f2 marks.csv | tail -n +2 | sort -u | wc -l', [{'cmd': r'cut.*-f\s*2.*wc\s+-l'}, {'out': '^3$'}]),
    ('Show the poem in capital letters.', 'tr a-z A-Z < poem.txt', [{'cmd': r'tr\s+'}, {'out': 'TWINKLE TWINKLE'}]),
    ('Count how many files are in <code>/etc</code>.', 'ls /etc | wc -l', [{'cmd': r'ls\s+/etc\s*\|\s*wc\s+-l'}, {'out': '^\\d+$'}])])}
''', kw=['exit status', '$?', 'PIPESTATUS', 'pipefail', '&&', '||', 'SIGPIPE', 'yes | head'])

K.lesson('levels', 'Pipes from school to research', f'''
<h3>Somebody has to wait</h3>
<p>What happens if the first person in the chain is much quicker than the second. Buckets pile up. Between two commands there is room for a certain amount, 64 kilobytes as a rule. When it is full, the kernel stops the left one until the right one has caught up. When it is empty, the right one waits. Nobody has to arrange this. The chain adapts by itself to its slowest member.</p>
<p>From this you can see where it is worth making something quicker. If the third member is slow, it is of no use to speed up the first. That is why experienced people put the member that throws the most away as far forward as possible. First <code>grep</code>, then <code>sort</code>. Sorting a hundred lines is quicker than sorting a million and then throwing almost all of them away.</p>
{ladder(
    '<p>The | symbol sends the output of one command into the next. sort orders lines, uniq -c counts repeats, cut picks columns, tr changes letters and wc -l counts lines. Joined together they answer questions in one line.</p>',
    '<p>A pipeline connects stdout of each command to stdin of the next and runs all of them at the same time. Filters read stdin and write stdout. The pipeline status is that of the last command unless pipefail is set, and PIPESTATUS holds every status.</p>',
    '<p>The shell calls pipe() to get a pair of descriptors, forks one child per command and uses dup2() to wire them. The kernel buffers data in the pipe, 65,536 bytes by default on Linux, and blocks a fast writer until the reader catches up, which gives natural flow control. When the reader exits, the next write sends SIGPIPE to the writer. Bash runs each part of a multi command pipeline in a subshell, so echo hi | read x sets x only in a child, unless shopt -s lastpipe is used.</p>',
    '<p>The pipe and filter style influenced software architecture (Shaw and Garlan), stream processing systems such as Apache Kafka and Apache Flink, and dataflow languages. Research on shell performance, such as the PaSh project (EuroSys 2021), automatically turns ordinary pipelines into parallel ones that use many CPU cores while giving the same output.</p>')}
{scene('the slow website', '<p>A site slows down and the engineer suspects a single visitor. One line answers it: <code>cut -d" " -f1 access.log | sort | uniq -c | sort -rn | head -n 5</code>. It prints the five IP addresses with the most requests. One address with 400,000 requests in an hour stands out, and a firewall rule blocks it.</p>')}
<h3>The idea behind it, in three sentences</h3>
<p>The people who built Unix wrote down how they wanted to work. Write programs that do one thing and do it well. Write programs that work together. Write programs that handle text, because that is a language that everybody understands.</p>
<p>Think of building bricks with which children have been building castles for decades. The bricks have hardly changed. There are not many kinds of them. But because every brick fits on every other one, the number of possible castles is endless. A finished plastic castle would be more beautiful on the first day, and on the second day boring.</p>
<p>This is why it pays to learn twelve small commands well instead of looking for the one great program. <code>sort</code> does not know that it is counting umbrellas. It does not have to know. Whoever put the chain together knows.</p>
<h3>A wrong belief: for real data you need a real program</h3>
<p>A pipeline looks like a makeshift solution, and people think that a proper tool has to follow. Often that is not true. <code>sort</code> can sort files that are larger than the memory, by writing intermediate results to the disk. A pipeline spreads itself over several processors, because every member is a program of its own. Files with many millions of lines are processed in this way every day. There are limits, for example if a text itself contains commas or line breaks. Then you should take a tool that knows about tables. But you will be surprised how rarely you reach them.</p>
<h3>What you should take with you</h3>
<ul><li><code>|</code> hands the output of the left command to the right one, and both work at the same time.</li><li>Build a chain up member by member and look at the result each time.</li><li><code>sort | uniq -c | sort -rn | head</code> answers &ldquo;what occurs most often&rdquo;.</li><li>Numbers need <code>sort -n</code>. <code>uniq</code> only sees neighbours, so sort first.</li><li>0 means success. In a chain only the last one counts, unless you set <code>pipefail</code>.</li></ul>
<p>Something for today: take a text of your own, a letter or a longer mail, save it as a file, and find out with the line from this chapter which ten words you use most often. The first places are boring, the words that everybody uses. Somewhere around place eight something appears that surprises you. That is your word.</p>
''', kw=['pipe()', 'pipe buffer', '65536', 'flow control', 'SIGPIPE', 'subshell', 'lastpipe', 'PaSh', 'stream processing'])

K.quiz('e', 'What does the | symbol do?', ['Ends a command', 'Sends the output of one command into the next', 'Runs a command as root', 'Saves output to a file'], 1, 'Pipe.', 'The pipe connects stdout of the left command to stdin of the right one.')
K.quiz('e', 'Which command counts the lines coming out of a pipe?', ['sort', 'wc -l', 'uniq', 'cut'], 1, 'Word count.', 'wc -l counts lines.')
K.quiz('e', 'Which option makes sort compare numbers?', ['-r', '-n', '-u', '-k'], 1, 'Numeric.', 'sort -n sorts by numeric value.')
K.quiz('e', 'What does tr a-z A-Z do?', ['Deletes letters', 'Turns small letters into capitals', 'Sorts letters', 'Counts letters'], 1, 'Translate.', 'tr translates each character of the first set into the second.')
K.quiz('m', 'uniq fruits.txt removes nothing, but the file has repeats. Why?', ['uniq is broken', 'uniq only removes repeats that are next to each other, sort first', 'The file is binary', 'You need -c'], 1, 'Adjacent lines.', 'Run sort before uniq.')
K.quiz('m', 'Which pipeline shows the 3 most common lines with their counts?', ['sort | uniq -c | sort -rn | head -n 3', 'uniq | sort | head', 'sort -u | head -n 3', 'wc -l | sort'], 0, 'Count, then rank.', 'Sort, count, sort by count descending, keep three.')
K.quiz('m', 'How do you get the user names (field 1) from /etc/passwd?', ['cut -f1 /etc/passwd', 'cut -d: -f1 /etc/passwd', 'tr : 1 /etc/passwd', 'sort -k1 /etc/passwd'], 1, 'Colon separated.', 'Fields in /etc/passwd are separated by colons.')
K.quiz('m', 'Plain sort puts 100 before 25. Why?', ['It is random', 'It compares characters from the left, and 1 comes before 2', 'It sorts by length', 'It is a bug'], 1, 'Text order.', 'Without -n, sort compares strings.')
K.quiz('m', 'cat nothere | sort, then echo $?. What is printed?', ['1', '0', '2', '127'], 1, 'Last command decides.', 'The status of a pipeline is that of sort, which succeeded.')
K.quiz('h', 'What does set -o pipefail change?', ['Pipes become faster', 'A pipeline fails if any command in it fails', 'Errors go into the pipe', 'Pipes are disabled'], 1, 'Any part.', 'With pipefail the status is the last non zero status in the pipeline.')
K.quiz('h', 'Why does yes | head -n 3 finish, even though yes never stops by itself?', ['yes has a limit', 'When head exits, the next write by yes gets SIGPIPE and ends it', 'The shell kills yes after 3 lines', 'head reads everything first'], 1, 'Writing to a closed pipe.', 'SIGPIPE ends a writer whose reader is gone.')
K.quiz('h', 'Which sends both stdout and stderr of cmd into grep?', ['cmd | grep x 2>&1', 'cmd 2>&1 | grep x', 'cmd > grep x', 'cmd 2| grep x'], 1, 'Redirect before the pipe.', '2>&1 must be on cmd, before the |.')
K.quiz('x', 'How big is a Linux pipe buffer by default?', ['512 bytes', '4 KB', '64 KB (65,536 bytes)', '1 MB'], 2, 'Sixteen pages.', 'pipe(7): since Linux 2.6.11 the capacity is 65,536 bytes.')

K.calc('e', 'fruits.txt has 8 lines with 5 different fruits. How many lines does sort fruits.txt | uniq print?', '5', 'One line per different fruit.', ['Repeats are removed after sorting.', 'Different fruits: 5.', eq('5 lines')], check=5)
K.calc('e', 'A pipeline has 4 commands joined by |. How many | symbols does it contain?', '3', 'One between each pair.', ['Commands: 4.', 'Gaps between them: 4 − 1.', eq('3 pipes')], check=3)
K.calc('m', 'A log has 1200 lines. 300 come from one IP address and the rest are spread evenly over 60 other addresses. How many requests does each of the other addresses make?', '15', 'Remaining lines over addresses.', ['Remaining: 1200 − 300 = 900.', 'Addresses: 60.', eq('900 ÷ 60 = 15')], check=15)
K.calc('m', 'sort -n on the numbers 10, 9, 100, 25. What is the second number in the output?', '10', 'Numeric order.', ['sort -n compares the values, not the characters.', 'Order: 9, 10, 25, 100.', eq('Second: 10')], check=10)
K.calc('m', 'A writer produces 1 MB per second and the reader takes 2 MB per second. With a 64 KB pipe, does the writer ever wait? Answer 1 for yes, 0 for no.', '0', 'Compare speeds.', ['The reader is faster than the writer.', 'The buffer never fills.', eq('0, the writer never waits')], check=0)
K.calc('h', 'false | true | false | true. With set -o pipefail, what is $? (false exits with 1)?', '1', 'The rightmost failure.', ['Statuses: 1 0 1 0.', 'pipefail returns the last non zero status.', eq('$? = 1')], check=1)

K.must('Pipe', 'A | B feeds stdout of A into stdin of B. Errors still go to the terminal unless you add 2>&1 before the |.')
K.must('sort and uniq', 'sort (-n numbers, -r reverse, -t, -k3 by field, -u unique, -h sizes). uniq needs sorted input, -c counts.')
K.must('Top N recipe', 'sort | uniq -c | sort -rn | head -n N finds the most common lines.')
K.must('cut and tr', 'cut -d, -f2 picks fields, cut -c1-8 characters. tr a-z A-Z translates, -d deletes, -s squeezes.')
K.must('Status', '$? is 0 for success. A pipeline reports its last command. PIPESTATUS shows all, set -o pipefail catches any failure.')

T = K.topic(
    slug='pipes-filters', topic='pipes-filters',
    step=(1, 'Streams and pipes', 'lx-power-1', 'Standard input, output and error, redirecting them to files, and joining commands with pipes into small data factories.', 'Intermediate'),
    title='Pipes and filters', short='Pipes and filters', badge='1.2', minutes=40, added='2026-11-23',
    lead='Join small commands with | to answer real questions in one line: sort, count, pick columns, change characters, and check that every step of a pipeline really worked.',
    desc='The pipe operator, the Unix philosophy, sort with -n -r -t -k -u -h, uniq and uniq -c, the top N recipe, cut with fields and characters, tr translate, delete and squeeze, exit status, PIPESTATUS, pipefail, && and ||, SIGPIPE, and how the kernel buffers a pipe.',
    summary='|, sort, uniq -c, cut, tr, wc, exit status, PIPESTATUS and pipefail.',
    keywords=['pipe', 'pipeline', 'sort', 'uniq', 'cut', 'tr', 'wc', 'pipefail', 'PIPESTATUS', 'exit status', 'filters'],
    recap='<p>A | B joins commands. sort, uniq -c, sort -rn, head finds the top lines. cut picks fields, tr changes characters. Check $? and use pipefail so failures are not hidden.</p>')
