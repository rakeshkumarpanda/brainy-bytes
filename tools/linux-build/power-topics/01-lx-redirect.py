# Power tools 1.1: standard streams and redirection. stdin, stdout, stderr, file descriptors 0 1 2, > >> >| 2> 2>&1
# &> < here documents, here strings, /dev/null, tee, noclobber. Sources: bash(1) REDIRECTION section and the GNU Bash
# Reference Manual 3.6 Redirections, stdin(3), null(4), GNU coreutils manual (tee), POSIX Shell Command Language 2.7.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('streams', 'Three streams for every command', f'''
<h3>The workshop with two chutes</h3>
<p>In a workshop for wooden toys there is an opening in the wall through which wood comes in. On the opposite side there are two chutes. The finished toys slide down the first. Down the second slide the notes: &ldquo;Plank 14 has a knot, could not use it.&rdquo; At the bottom both chutes end in the same box. If you empty the box, you have toys and notes in a jumble.</p>
<p>The carpenter does not know where the chutes lead. He puts the toys into the left one and the notes into the right one, and what happens after that is not his business. If you want to, you can put a second box under the right chute. He would not even notice.</p>
<p>Every program on Linux is this workshop. When it starts, it has three open channels. Through the first something comes in. Through the second the results go out. Through the third the messages go out. They are called standard streams, and each has a number.</p>
{table(['Number', 'Name', 'Normally connected to', 'Used for'], [
    ['0', 'stdin (standard input)', 'the keyboard', 'Data the program reads'],
    ['1', 'stdout (standard output)', 'the terminal', 'Normal results'],
    ['2', 'stderr (standard error)', 'the terminal', 'Error messages and warnings']])}
<p>On your screen both chutes end in the same box. That is why a result and an error message look the same, and why many people never learn that they are two different things. But they are, and from this follows one of the most useful skills on the command line: you can put a box of your own under each chute. This is called redirection.</p>
<p>Please note who moves the boxes. It is the shell. It arranges everything before the command begins at all. The command itself knows nothing about it, just as the carpenter knows nothing.</p>
{run('One command, two streams', """ls notes.txt nothere
ls notes.txt nothere > /dev/null
ls notes.txt nothere 2> /dev/null""", note='The first line shows both streams. In the second, stdout goes to /dev/null, a special file that swallows everything, so only the error is left. In the third, the error is thrown away and only the result is left.')}
<p>Here a command is given two names, of which one does not exist. In the first run you see both, the error and the result. In the second the results go into a hole in the ground, and what is left is the error. In the third it is the other way round. The command was the same all three times. Only the boxes were different.</p>
<p>The hole in the ground is called <code>/dev/null</code>. You can throw in as much as you like, and it will never be full. It is there for everything that you do not want to see.</p>
{note('/dev/null is a real file in the tree, a character device. Writing to it always succeeds and the data disappears. Reading from it gives end of file at once.', 'tip')}
''', kw=['stdin', 'stdout', 'stderr', 'file descriptor', '0 1 2', 'standard streams', '/dev/null'])

K.lesson('output', 'Sending output to files: > and >>', f'''
<h3>A fresh page or the next line</h3>
<p>You keep a diary. Every evening you can do one of two things. You can take a fresh page and throw the old one away. Or you can go on writing under the last line. Both are &ldquo;writing in the diary&rdquo;. But the result after a year is rather different.</p>
<p>The shell has a character for each. <code>&gt;</code> takes a fresh page. <code>&gt;&gt;</code> writes on.</p>
{cmdtable([
    ('cmd > FILE', 'stdout to FILE. FILE is created, or emptied first if it exists', 'ls > list.txt'),
    ('cmd >> FILE', 'stdout added to the end of FILE', 'date >> log.txt'),
    ('cmd 2> FILE', 'stderr to FILE', 'find / -name x 2> errors.txt'),
    ('cmd 2>> FILE', 'stderr added to the end of FILE', 'backup.sh 2>> errors.log'),
    ('cmd > FILE 2>&1', 'stdout to FILE, then stderr to the same place', 'backup.sh > all.log 2>&1'),
    ('cmd &> FILE', 'Bash shortcut for both streams to FILE', 'make &> build.log'),
    ('set -o noclobber', 'Make > refuse to overwrite an existing file (>| forces it)', 'set -o noclobber')])}
{run('Saving and adding', """ls > list.txt
cat list.txt
echo "first" > diary.txt
echo "second" >> diary.txt
cat diary.txt
echo "oops" > diary.txt
cat diary.txt""", note='list.txt appears in its own listing, because the shell creates the file before ls starts. The last &gt; replaced the whole diary with one line.')}
<p>Follow the diary in this box. First &ldquo;first&rdquo; is written, then &ldquo;second&rdquo; is added, and both are there. Then comes a line with a single arrow, and what is left is &ldquo;oops&rdquo;. The two old sentences are gone, without a question and without a message. One character too few. If you are unsure whether there is already something in a file, take the double arrow. It can never destroy anything.</p>
<p>And did you notice the small oddity at the beginning? <code>ls &gt; list.txt</code> writes a list of the files, and <code>list.txt</code> itself is in it. This is a clue to the order of things. First the shell puts the empty file there. Only then does <code>ls</code> begin to look around, and by that time it already exists.</p>
<p>You can turn this order into a little trick. <code>&gt; empty.txt</code>, an arrow without any command in front of it, does only the first half: it puts an empty file there, or empties an existing one. People use this to clear a log that has grown too large without deleting the file itself. That matters, because a running program may be holding this file open, and if you deleted it, the program would go on writing into something that nobody can see any more.</p>
<p>From this follows an accident that sooner or later happens to everybody.</p>
{note('A classic accident: sort data.txt &gt; data.txt leaves an empty file. The shell empties data.txt before sort starts reading it. Write to a new name and rename it afterwards.', 'warn')}
<p>You want to sort a file and write the result into the same file. The shell first makes a fresh page, that is, it empties the file. Then <code>sort</code> begins, opens it, and finds nothing. It sorts nothing, neatly, and the content is gone. It is as if you had asked somebody to copy out a letter, and had pulled the paper from under their pen to give it to them as writing paper. So always write into a new file and rename it afterwards.</p>
<h3>Put the second box beside the first</h3>
<p>Often you want results and messages in the same file, for a log for instance. For this there is the strange sequence of characters <code>2&gt;&amp;1</code>. Read it aloud like this: &ldquo;Let number 2 go to the place to which number 1 is going at this moment.&rdquo; The words &ldquo;at this moment&rdquo; are decisive.</p>
{run('The order of 2>&1 matters', """ls notes.txt nothere > out1.txt 2>&1
cat out1.txt
ls notes.txt nothere 2>&1 > out2.txt
cat out2.txt""", note='Redirections are read from left to right. 2&gt;&amp;1 means: make stream 2 go where stream 1 goes right now. In the first command, stream 1 already points at out1.txt, so both end up there. In the second, stream 1 still points at the terminal when 2&gt;&amp;1 is read, so the error stays on screen.')}
<p>Take a pencil and go from left to right. In the first command it says: number 1 goes into <code>out1.txt</code>. Then: number 2 goes to where number 1 is going, so also into <code>out1.txt</code>. Both are in it. In the second it says first: number 2 goes to where number 1 is going. At this moment number 1 is still going to the screen. So number 2 goes to the screen. Only then is number 1 moved to the file. Number 2 stays where it was put.</p>
<p>It is like two people on a ferry. &ldquo;Stand where Paul is standing.&rdquo; If Paul then walks away, you are still standing at the old place. <code>2&gt;&amp;1</code> does not mean &ldquo;follow Paul&rdquo;. It means &ldquo;stand where he is standing now&rdquo;.</p>
{play('lx-redirect')}
<p>Type both variants into the animation and watch the table of the streams at every step. It is read from left to right, as the shell does it. After that you will no longer have to learn the order by heart, because you can work it out. If you would rather not think about it, bash also knows the short form <code>&amp;&gt;</code> for both at once.</p>
{run('A safety catch', """set -o noclobber
echo "new" > notes.txt
echo "forced" >| diary.txt
cat diary.txt""", note='With noclobber on, &gt; refuses to replace an existing file. &gt;| overrides the catch on purpose.')}
<p>If you tend to forget the second arrow, switch on <code>noclobber</code>. Then the single arrow refuses to destroy an existing file. With <code>&gt;|</code> you say: yes, I mean it.</p>
''', kw=['>', '>>', '2>', '2>&1', '&>', 'append', 'overwrite', 'noclobber', '>|', 'order of redirections', 'log file'])

K.lesson('input', 'Feeding input: <, here documents and here strings', f'''
<h3>Reading to somebody instead of giving them the book</h3>
<p>If you want your grandfather to know what is in the letter, you can hand him the letter. Then he has the envelope in his hand and sees who sent it. Or you can read it to him. Then he hears only the words. The envelope is missing.</p>
<p>A command can also receive its input in two ways. Either you tell it the name of a file, and it opens it itself. Or the shell opens the file and reads it to the command. For this there is the arrow in the other direction: <code>&lt;</code>.</p>
{cmdtable([
    ('cmd < FILE', 'stdin reads from FILE instead of the keyboard', 'wc -l < fruits.txt'),
    ("cmd << 'END' ... END", 'Here document: the lines up to END become stdin', "cat << 'END'"),
    ('cmd << END ... END', 'Same, but $variables and $(commands) inside are expanded', 'cat << END'),
    ('cmd <<< "text"', 'Here string (bash): one piece of text plus a newline becomes stdin', 'tr a-z A-Z <<< "hi"')])}
{run('Reading from a file and from text', """wc -l fruits.txt
wc -l < fruits.txt
sort < fruits.txt > sorted.txt
head -n 3 sorted.txt
tr a-z A-Z <<< "shout this"
cat << END
Hello $USER, today is a good day.
Your home is $HOME.
END
cat << 'END'
Quoted: $USER stays as it is.
END""", note='wc prints the file name only when it opened the file itself. With &lt; the shell opens the file, and wc only sees a stream. With a quoted end word the here document is taken literally.')}
<p>Compare the first two outputs. With <code>wc -l fruits.txt</code> there stands <code>8 fruits.txt</code>. With <code>wc -l &lt; fruits.txt</code> there stands only <code>8</code>. In the first case wc held the envelope in its hand. In the second it only heard words and does not know where they came from. In scripts, where you want to calculate with the number, the second form is a blessing, since you do not have to cut the name off first.</p>
<p>Next comes <code>&lt;&lt;&lt;</code>, the here string. It is for a single short sentence, read out directly.</p>
<p>And then the most useful of them, the here document with <code>&lt;&lt;</code>. It says: everything from here to the word END is the text. You can write a whole page in the middle of a command, without creating a file for it. The end word can be chosen freely. It must stand alone on its line, so that the shell recognises it.</p>
<p>There is a subtle point here. In the first example <code>$USER</code> was replaced by the name. In the second, where the end word stands in quotation marks, it remained as it was. The quotation marks around END say: read this out letter for letter, and do not think about it. You need this when you write a script with a script and the dollar signs are meant for later.</p>
<h3>The book of recipes with a gap</h3>
<p>It is worth looking at both here documents once more side by side, since the difference decides whether a script works. Think of a letter that a secretary is to type for you. You dictate: &ldquo;Dear customer name, thank you for your order.&rdquo; A good secretary puts in the real name. That is the version without quotation marks. The shell reads along, sees <code>$USER</code>, and puts in what it knows.</p>
<p>Now you are writing instructions for secretaries. In them it says: &ldquo;Write Dear customer name at the top.&rdquo; Here nothing at all may be put in, because the gap itself is what you want to pass on. That is the version with <code>'END'</code> in quotation marks.</p>
<p>People who confuse the two get files in which, at the places where a dollar sign should be, there is nothing. The shell looked for a value, did not find one, and wrote an empty space. If a configuration file that you have generated has strange holes in it, look first at whether the end word had quotation marks.</p>
{note('A here document is the usual way for a script to write a whole configuration file in one go. Use &lt;&lt;- (with a dash) to let the closing word and the lines be indented with tab characters.', 'tip')}
<h3>A second example: the settings for forty screens</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small railway museum on the Swedish west coast forty screens hang beside the exhibits. Each is driven by a tiny computer with Linux, and each needs a settings file with six lines, which differ only in the number of the room. Agnes had been opening an editor on each of them. After the third she had made two typing errors.</p>
<p>Then she writes a small script. In it there is a here document with the six lines, and where the number of the room belongs it says <code>$ROOM</code>. The shell fills it in. She calls the script forty times with a different number, and it takes four minutes.</p>
<p>The part that she is proudest of is not the speed. When the colour of the writing is to be changed in the summer, there is one place at which it stands. Before, there were forty. A here document is a letter with a gap for the name, and the shell fills in the gap.</p>
''', kw=['<', 'input redirection', 'here document', 'heredoc', '<<', '<<-', 'here string', '<<<'])

K.lesson('tee', 'Seeing and saving at the same time: tee', f'''
<h3>The tap with two outlets</h3>
<p>In a garden there is often a small piece in the shape of a T at the water pipe. Water comes in at one end and flows out at two. One goes to the lawn, the other fills the watering can. Neither gets less.</p>
<p>When you redirect with <code>&gt;</code>, everything goes into the file, and you see nothing any more. If the command takes ten minutes, you sit in front of a black window for ten minutes and do not know whether it is running. <code>tee</code> is the T piece. It lets everything through to the screen and writes it into a file at the same time.</p>
{cmdtable([
    ('cmd | tee FILE', 'Show the output and save it to FILE', 'ls -l | tee listing.txt'),
    ('cmd | tee -a FILE', 'Show it and add it to the end of FILE', 'date | tee -a runs.log'),
    ('cmd | sudo tee FILE', 'Write a root owned file, because sudo echo x > file does not work', 'echo 1 | sudo tee /proc/sys/net/ipv4/ip_forward')])}
{run('tee in action', """ls logs | tee folder.txt
cat folder.txt
date -u -d '2026-11-23 10:00' | tee -a runs.log
date -u -d '2026-11-23 11:00' | tee -a runs.log
wc -l runs.log""", note='The | symbol connects commands, the subject of the next chapter. tee prints what it receives and also writes it to the file.')}
<p>The vertical line in it hands the output of the left command to the right one. The whole next chapter is about it. For now it is enough to read it as &ldquo;and then on to&rdquo;. With <code>-a</code>, for append, tee writes on, just as <code>&gt;&gt;</code> does.</p>
{note('sudo echo hi &gt; /etc/motd fails with Permission denied, because the redirection is done by your own shell before sudo runs. echo hi | sudo tee /etc/motd works, because tee runs as root and opens the file itself.', 'warn')}
<p>This note explains a riddle at which people regularly despair. You type <code>sudo echo hi &gt; /etc/motd</code>, and it says &ldquo;Permission denied&rdquo;, even though there is a <code>sudo</code> in front of it. Think of who moves the boxes. The arrow is dealt with by your shell, with your rights, before <code>sudo</code> has begun at all. So only the word echo gets the great power, and that does not need it. With <code>| sudo tee /etc/motd</code> it is different. Here <code>tee</code> opens the file, and <code>tee</code> runs as root.</p>
{lab('Steer the streams', [
    ('Save the listing of your home folder (<code>ls</code>) into <code>list.txt</code>.', 'ls > list.txt', [{'has': ['list.txt', 'notes.txt']}]),
    ('Add the line <code>done</code> to the end of <code>list.txt</code>.', 'echo done >> list.txt', [{'has': ['list.txt', 'done']}, {'has': ['list.txt', 'notes.txt']}]),
    ('Run <code>ls notes.txt nothere</code> and send only the error message into <code>err.txt</code>.', 'ls notes.txt nothere 2> err.txt', [{'has': ['err.txt', 'nothere']}, {'out': '^notes\\.txt$'}]),
    ('Run the same ls but throw the error away into /dev/null.', 'ls notes.txt nothere 2> /dev/null', [{'cmd': r'2>\s*/dev/null'}, {'out': '^notes\\.txt$'}]),
    ('Run it again and send both streams into <code>all.txt</code>, writing 2&gt;&amp;1 after the file.', 'ls notes.txt nothere > all.txt 2>&1', [{'cmd': r'>\s*all\.txt\s+2>&1'}, {'has': ['all.txt', 'nothere']}, {'has': ['all.txt', 'notes.txt']}]),
    ('Count the lines of <code>fruits.txt</code> by feeding the file to <code>wc -l</code> with &lt;.', 'wc -l < fruits.txt', [{'cmd': r'wc\s+-l\s*<\s*fruits\.txt'}, {'out': '^8$'}]),
    ('Show the words of <code>poem.txt</code> in capitals and keep a copy in <code>loud.txt</code> using tee.', "tr a-z A-Z < poem.txt | tee loud.txt", [{'has': ['loud.txt', 'TWINKLE']}, {'out': 'TWINKLE'}])])}
''', kw=['tee', 'tee -a', 'sudo tee', 'pipe', 'save and show', 'Permission denied sudo echo'])

K.lesson('levels', 'Redirection from school to research', f'''
<h3>Numbers for open doors</h3>
<p>What is behind the numbers 0, 1 and 2? For every program the kernel keeps a small list of its open doors. Door 0, door 1, door 2, and if the program opens a file, it gets the next free one, door 3. The program never says &ldquo;write into the file /home/anna/list.txt&rdquo;. It says &ldquo;write to door 1&rdquo;. Where door 1 leads is written in the list of the kernel.</p>
<p>So when the shell redirects something, it does nothing more than change the list before the program starts. Door 1 now leads into a file. The program goes on saying &ldquo;door 1&rdquo; and has noticed nothing. In one small idea lies the reason why every one of the thousands of programs can be redirected without a single author having had to do anything for it.</p>
{ladder(
    '<p>Commands read from stdin and write results to stdout and errors to stderr. &gt; saves output in a file, &gt;&gt; adds to it, 2&gt; catches errors, &lt; reads from a file and tee shows and saves at the same time.</p>',
    '<p>The shell performs redirections before executing the command, processing them left to right. n&gt;&amp;m duplicates descriptor m onto n. Here documents and here strings supply stdin from the script itself. /dev/null discards writes.</p>',
    '<p>Inside, the shell forks, then in the child calls open() for each file and dup2() to place it on descriptor 0, 1 or 2, and finally execve() the program, which inherits the descriptor table. That is why programs need no code for redirection. 2&gt;&amp;1 is literally dup2(1, 2). Bash creates here documents as temporary files or pipes. stdout to a terminal is line buffered by the C library, but block buffered to a file or pipe, which explains why output order can change when redirected.</p>',
    '<p>The idea that every resource looks like a file descriptor ("everything is a file") was pushed further by Plan 9 from Bell Labs, and today appears in Linux as /proc and /sys, eventfd, timerfd and signalfd. Research on capability systems such as Capsicum treats file descriptors as unforgeable access tokens, so a sandboxed program can use only the descriptors it was given.</p>')}
{scene('the nightly backup', '<p>A cron job runs <code>/usr/local/bin/backup.sh &gt;&gt; /var/log/backup.log 2&gt;&amp;1</code> at 02:00. Normal progress and errors both land in one growing log. With <code>2&gt;&amp;1 &gt;&gt; file</code> in the wrong order, errors would go to the cron daemon instead, which mails them to root, and nobody reads that mail box.</p>')}
<h3>A second example: the quiet error of the night</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Bruneck a small company makes labels for wine bottles. Every night a script fetches the orders. The person who set it up had written at the end: <code>&gt; /dev/null 2&gt;&amp;1</code>. He wanted the screen to stay clean.</p>
<p>For four months everything is fine. Then no orders arrive any more. Nobody notices for two days, because it is a quiet week. When Greta looks into it, there is no log, no message, nothing. All that the script had said had been thrown into the hole, night after night, including &ldquo;certificate expired&rdquo;, on the first day.</p>
<p>She changes the end of the line to <code>&gt;&gt; /var/log/orders.log 2&gt;&amp;1</code>. Two arrows, so that it is added. Both streams, so that the errors are in it too. And because a log that nobody reads is not worth much more than a hole, she adds a second line that sends a mail when the script has failed.</p>
<p><code>/dev/null</code> is meant for things of which you know that they do not matter. If you throw away messages that you have never read, you are not tidying up. You are covering your ears.</p>
<h3>How to read a long line aloud</h3>
<p>In real scripts you will meet lines such as <code>backup.sh &lt; list.txt &gt; backup.log 2&gt; errors.log</code>. They look like a tangle and are quite easy to say aloud. Take the command first, and then one box after another. &ldquo;Run the backup. Read from list.txt. Put the results into backup.log. Put the messages into errors.log.&rdquo; Four short sentences.</p>
<p>Make a habit of this saying aloud. You will notice that the arrows always point in the direction in which the data flows: <code>&lt;</code> points towards the command, <code>&gt;</code> away from it. A number directly in front of an arrow, without a space, says which chute is meant. If there is no number, it is chute 1. And if there is an <code>&amp;</code> directly behind the arrow, then a number follows and not the name of a file. Without this <code>&amp;</code>, <code>2&gt;1</code> would create a file with the name 1, and people find such files again and again in the folders of beginners. If you ever see one there, you now know the story behind it.</p>
<h3>A wrong belief: if there is something in the file, it worked</h3>
<p><code>command &gt; result.txt</code>, the file is there, all is well. But the shell creates the file before the command begins. It is there even if the command does not exist at all. It is then empty, or it is half full because something broke off in the middle. So look at two things: whether it is full, with <code>wc -l</code> for instance, and whether the command was satisfied. How you ask it that is in the next chapter.</p>
<h3>What you should take with you</h3>
<ul><li>Every program has three channels: 0 comes in, 1 results, 2 messages.</li><li><code>&gt;</code> a fresh page, <code>&gt;&gt;</code> write on. The shell empties the file before the command begins.</li><li><code>2&gt;&amp;1</code> means: to where number 1 is going at this moment. So it belongs after the file.</li><li><code>&lt;</code> reads a file out, <code>&lt;&lt;END</code> a whole text, <code>&lt;&lt;&lt;</code> a sentence.</li><li><code>tee</code> writes and shows at the same time, and with <code>sudo</code> it opens files that you may not open yourself.</li></ul>
<p>Something for today: type <code>ls notes.txt nothere</code> with four different endings so that the following happens. Only the result in a file. Only the error in a file. Both in one. Both in two separate ones. Write down beforehand what you expect on the screen each time. If all four are right, you have mastered something that many people only copy from others for years.</p>
''', kw=['fork', 'dup2', 'execve', 'file descriptor table', 'buffering', 'Plan 9', 'everything is a file', 'Capsicum'])

K.quiz('e', 'Which file descriptor number is standard error?', ['0', '1', '2', '3'], 2, '0 in, 1 out, 2 errors.', 'stderr is descriptor 2.')
K.quiz('e', 'What does ls > list.txt do if list.txt already exists?', ['Adds to the end', 'Replaces its content', 'Refuses', 'Asks first'], 1, 'Single arrow.', '> empties the file and writes the new output.')
K.quiz('e', 'Which operator adds output to the end of a file?', ['>', '>>', '<', '|'], 1, 'Two arrows.', '>> appends.')
K.quiz('e', 'Where does data written to /dev/null go?', ['To the screen', 'Nowhere, it is thrown away', 'To a log file', 'To the trash folder'], 1, 'The bit bucket.', '/dev/null discards everything written to it.')
K.quiz('m', 'You want only the error messages of a command in errors.txt. Which form?', ['cmd > errors.txt', 'cmd 2> errors.txt', 'cmd < errors.txt', 'cmd | errors.txt'], 1, 'Number 2.', '2> redirects stderr only.')
K.quiz('m', 'Which sends both stdout and stderr to all.log?', ['cmd 2>&1 > all.log', 'cmd > all.log 2>&1', 'cmd 2> all.log', 'cmd >> 2 all.log'], 1, 'File first, then copy.', 'Left to right: stdout to the file, then stderr to where stdout points.')
K.quiz('m', 'Why does sort data.txt > data.txt leave data.txt empty?', ['sort has a bug', 'The shell empties data.txt before sort reads it', 'The disk is full', 'Because of noclobber'], 1, 'Redirection happens first.', 'The file is truncated when the shell sets up the redirection.')
K.quiz('m', 'In cat << \'END\' ... END, what happens to $USER in the text?', ['It becomes your user name', 'It stays as the literal text $USER', 'It causes an error', 'It is removed'], 1, 'Quoted end word.', 'Quoting the end word disables expansion inside the here document.')
K.quiz('m', 'echo hi | sudo tee /etc/motd works but sudo echo hi > /etc/motd fails. Why?', ['tee is faster', 'The redirection is done by your own shell, not by sudo', 'echo cannot run as root', '/etc/motd is special'], 1, 'Who opens the file.', 'Your unprivileged shell opens the file for >, while tee runs as root.')
K.quiz('h', 'ls notes.txt nothere 2>&1 > out.txt. Where does the error message go?', ['out.txt', 'The terminal', '/dev/null', 'Nowhere'], 1, 'Copy at that moment.', 'When 2>&1 is read, stdout still points at the terminal.')
K.quiz('h', 'wc -l < fruits.txt prints only 8, without the file name. Why?', ['wc is broken', 'The shell opened the file, so wc only sees a stream with no name', 'Because of -l', 'The file is empty'], 1, 'Who opened it.', 'With < the command reads stdin and never learns the file name.')
K.quiz('h', 'What does set -o noclobber change?', ['> refuses to overwrite existing files', '>> stops working', 'Errors are hidden', 'Pipes are disabled'], 0, 'No clobbering.', 'With noclobber, > fails on an existing file and >| forces it.')
K.quiz('x', 'Which system call does the shell use to make 2>&1 happen?', ['open', 'dup2(1, 2)', 'pipe', 'kill'], 1, 'Duplicate a descriptor.', 'dup2 copies descriptor 1 onto descriptor 2.')

K.calc('e', 'You run echo a > f, then echo b >> f, then echo c >> f. How many lines does f have?', '3', 'One write, then two appends.', ['> writes 1 line.', 'Each >> adds 1 line.', eq('1 + 2 = 3 lines')], check=3)
K.calc('e', 'You run echo a >> f, echo b >> f, then echo c > f. How many lines are left?', '1', 'The last > replaces everything.', ['After two appends: 2 lines.', '> empties the file and writes 1 line.', eq('1 line')], check=1)
K.calc('m', 'A cron job appends 6 lines to a log every hour. How many lines after one full day?', '144', 'Lines per hour times hours.', ['Lines per run: 6.', 'Runs per day: 24.', eq('6 × 24 = 144 lines')], check=144)
K.calc('m', 'A command prints 40 lines, 7 of them on stderr. You run it with 2> /dev/null. How many lines appear on screen?', '33', 'Only stdout is left.', ['Total: 40.', 'Errors thrown away: 7.', eq('40 − 7 = 33 lines')], check=33)
K.calc('m', 'A log line is about 120 bytes and 5000 lines are appended every day. About how many megabytes does the log grow per 30 day month (1 MB = 1,000,000 bytes)?', '18', 'Bytes per day, times days.', ['Per day: 120 × 5000 = 600,000 bytes.', 'Per month: 600,000 × 30 = 18,000,000 bytes.', eq('18 MB')], check=18)
K.calc('h', 'A program writes 3 lines to stdout and 2 to stderr. You run prog > a.txt 2>&1 | wc -l. What number does wc print?', '0', 'Nothing is left for the pipe.', ['Both streams go to a.txt.', 'The pipe receives nothing.', eq('wc -l prints 0')], check=0)

K.must('Streams', '0 stdin (keyboard), 1 stdout (results), 2 stderr (errors). Both outputs show on the terminal until redirected.')
K.must('Output', '> replaces, >> appends, 2> catches errors, &> or > f 2>&1 catches both. The file is emptied before the command runs.')
K.must('Order', 'Redirections run left to right. 2>&1 copies where stdout points at that moment, so write it after > file.')
K.must('Input', '< file feeds a file, << END is a here document (quote END to stop expansion), <<< is a here string.')
K.must('tee and /dev/null', 'tee shows and saves (tee -a appends, sudo tee writes root files). /dev/null throws output away.')

T = K.topic(
    slug='redirection', topic='redirection',
    step=(1, 'Streams and pipes', 'lx-power-1', 'Standard input, output and error, redirecting them to files, and joining commands with pipes into small data factories.', 'Intermediate'),
    title='Streams and redirection', short='Redirection', badge='1.1', minutes=40, added='2026-11-23',
    lead='Learn the three streams every program has, send output and errors to files, feed files and text into commands, and use tee to watch and save at the same time.',
    desc='stdin, stdout and stderr, file descriptors 0, 1 and 2, > and >>, 2> and 2>&1 and why their order matters, &>, noclobber, < input, here documents and here strings, /dev/null, tee and sudo tee, and how the shell uses dup2 inside.',
    summary='stdin, stdout, stderr, >, >>, 2>&1, <, here documents, /dev/null and tee.',
    keywords=['redirection', 'stdout', 'stderr', 'stdin', '2>&1', '>>', 'here document', '/dev/null', 'tee', 'file descriptor'],
    recap='<p>Three streams: 0 in, 1 out, 2 errors. &gt; replaces, &gt;&gt; appends, 2&gt;&amp;1 after the file joins errors, &lt; and here documents feed input, tee shows and saves.</p>')
