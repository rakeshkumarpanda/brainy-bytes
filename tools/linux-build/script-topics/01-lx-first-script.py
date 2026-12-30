# Shell scripting 1.1: your first scripts. What a script is, the shebang line, chmod +x, four ways to run a script
# (./script, bash script, source, PATH), comments, positional parameters $0 $1..$9 ${10} $# "$@" "$*", exit status,
# exit, $?, true and false, echo and printf, read, here documents, messages to stderr. Sources: bash(1) sections
# INVOCATION, Positional Parameters, Special Parameters, EXIT STATUS, SHELL BUILTIN COMMANDS (read, printf, exit,
# source), execve(2) for the #! line, the GNU Bash Reference Manual chapter 3.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('first', 'A script is a file of commands', f'''
<h3>The note for the person who waters the plants</h3>
<p>You are going away for two weeks, and a neighbour is going to look after the flat. You could telephone every evening and say what has to be done. Or you write a note and put it on the kitchen table: &ldquo;1. Open the window in the living room for ten minutes. 2. Water the plants, the big one twice. 3. Take the post out of the box. 4. Close the window.&rdquo; The neighbour reads it from top to bottom, does one thing after another, and you do not have to be there.</p>
<p>A shell script is such a note. It is a completely ordinary text file in which commands stand that you could also type yourself. bash reads it from top to bottom and carries out line after line. Nothing in it is new. You have already learned the words. What is new is only that you write them down once and can then use them a thousand times.</p>
<p>When is it worth it? A good rule: as soon as you do something for the third time. The first time you are finding out how it works. The second time you remember. The third time you are doing a machine&rsquo;s work.</p>
{steps('Write and run a script', [
    'Create the file with an editor, for example nano greet.sh.',
    'Make the first line the shebang: #!/bin/bash. It tells the kernel which program should read the file.',
    'Write the commands, one per line. Lines that start with # are comments and are ignored.',
    'Make it executable once: chmod +x greet.sh.',
    'Run it with its path: ./greet.sh. The ./ is needed because the current folder is not in PATH.'])}
<p>Two of these steps need an explanation.</p>
<p>The first line, <code>#!/bin/bash</code>, is called the shebang. It says who is to read the note. If you leave a note for a neighbour who only speaks Polish, you write at the top &ldquo;for Mrs Nowak&rdquo;, so that nobody else puzzles over it. The kernel looks at the first two characters of the file. If they are <code>#!</code>, it reads the path that follows and starts this program, with your file as its reading matter. If it said <code>#!/usr/bin/python3</code>, the same file would be read by Python.</p>
<p>And the <code>./</code> at the start you know from the chapter on the environment. The shell looks only in the drawers that are in PATH. The folder in which you are standing is not one of them. With <code>./</code> you say: the one that is lying here.</p>
{run('Your first script', """cat > greet.sh <<'EOF'
#!/bin/bash
# greet.sh: say hello to everyone named on the command line
echo "Script: $0, number of names: $#"
for name in "$@"; do
  echo "Hello, $name!"
done
EOF
chmod +x greet.sh
ls -l greet.sh
./greet.sh Asha "Ravi Kumar"
bash greet.sh Meera
greet.sh""", note='The here document (cat with EOF) writes the script in one go. chmod +x added the x bits. Typing greet.sh alone fails with status 127, because bash looks for commands only in the PATH folders.')}
<p>Go through the script. <code>$0</code> is the name under which it was called. <code>$#</code> is the number of words that were given to it. Then comes a loop that greets each name. You do not need to understand loops yet, they come two chapters later. But look at the output: Asha is one person, and &ldquo;Ravi Kumar&rdquo; is one person too, because of the quotation marks.</p>
<p>Then compare the three ways of calling it. With <code>./greet.sh</code> it works because it is executable. With <code>bash greet.sh</code> it would work even without this permission, since you start bash and only hand it a file to read. And <code>greet.sh</code> alone fails, because nobody finds it.</p>
{table(['How you run it', 'Needs x bit?', 'Runs in', 'Typical use'], [
    ['<code>./greet.sh</code>', 'yes', 'a new bash process (from the shebang)', 'the normal way'],
    ['<code>bash greet.sh</code>', 'no', 'a new bash process', 'testing, or when you cannot chmod'],
    ['<code>source greet.sh</code> or <code>. greet.sh</code>', 'no', 'the current shell', 'loading variables and functions, such as ~/.bashrc'],
    ['<code>greet.sh</code>', 'yes', 'a new bash process', 'after copying it into a folder on PATH, such as ~/bin']])}
<p>The third line of the table, <code>source</code>, differs from all the others. There no new shell is started. Your own shell reads the note and does what it says. If it says <code>cd</code> in it, you are somewhere else afterwards. This is what you want for settings, and what you do not want for work. For work the neighbour should come, do it and go again, and leave your desk as it was.</p>
{note('Use #!/bin/bash when the script uses bash features such as [[ ]] or arrays. #!/bin/sh asks for a plain POSIX shell, which on Debian and Ubuntu is dash, and many bash features fail there.', 'warn')}
<h3>Write for the person who will read it in a year</h3>
<p>Lines that begin with <code>#</code> are ignored by bash. They are for people. Put one at the top saying in a sentence what the script does and how it is called. Put one wherever you did something odd, and write why and not what. &ldquo;Wait 5 seconds&rdquo; can be seen from the line. &ldquo;The printer needs 5 seconds after waking up, otherwise it swallows the first page&rdquo; cannot be seen from it.</p>
<p>The person who will read it in a year is in most cases you yourself. And you will have forgotten everything.</p>
''', kw=['shell script', 'shebang', '#!/bin/bash', 'chmod +x', './script', 'bash script.sh', 'source', 'comment', 'sh vs bash', 'dash'])

K.lesson('args', 'Arguments: $1, $2, $# and "$@"', f'''
<h3>A form with gaps</h3>
<p>At the town hall there are forms. &ldquo;I hereby register the dog ______ of the breed ______.&rdquo; The form is always the same. Only what goes into the gaps is different each time. Nobody would think of printing a separate form for every dog.</p>
<p>A script is just as useful once it has gaps. What you write after its name fills them. These words are called arguments, and inside the script they are called <code>$1</code>, <code>$2</code>, <code>$3</code> and so on, in the order in which they came.</p>
{table(['Parameter', 'Holds'], [
    ['<code>$0</code>', 'the name the script was started with'],
    ['<code>$1</code> ... <code>$9</code>, <code>${10}</code>', 'the arguments, one each'],
    ['<code>$#</code>', 'how many arguments there are'],
    ['<code>"$@"</code>', 'all arguments, each kept as its own word (almost always what you want)'],
    ['<code>"$*"</code>', 'all arguments joined into one word with spaces'],
    ['<code>shift</code>', 'drops $1 and moves the others down by one'],
    ['<code>${1:-default}</code>', '$1, or the default when it is empty or missing']])}
{play('lx-args')}
<p>Use the animation to see where one word ends and the next begins. Type <code>New Delhi</code> once with quotation marks and once without. Without them two gaps are filled, and all the ones after them have moved along by one. This moving along is the cause of many strange faults. The script receives a city where it expected an age.</p>
{run('Arguments in action', """cat > args.sh <<'EOF'
#!/bin/bash
echo "name: $0  count: $#"
echo "first: $1  second: $2"
echo "all, one per line:"
printf '  [%s]\\n' "$@"
shift
echo "after shift: $# left, first is now $1"
EOF
bash args.sh Asha "New Delhi" 42
bash args.sh
cat > hello.sh <<'EOF'
#!/bin/bash
name=${1:-friend}
echo "Hello, $name!"
EOF
bash hello.sh
bash hello.sh Ravi""", note='printf repeats its format for every argument, so it prints each one in brackets. The quotes kept "New Delhi" as one argument. With no arguments, $1 is empty and ${1:-friend} falls back to friend.')}
<p>Three things in this box are worth pausing over.</p>
<p><code>"$@"</code> with quotation marks stands for all the arguments, each in one piece. This is the form that you should always use when you pass on everything. Its brother <code>$*</code> glues them all together into one long word, and hardly anybody ever needs that.</p>
<p><code>shift</code> throws the first one away, and all the others move up. The second is now the first. It is like at the counter: whoever has been served goes, and the queue moves forward by one place.</p>
<p>And then what is perhaps the most useful line of this lesson: <code>name=${{1:-friend}}</code>. It says: take the first argument, but if there is none, take &ldquo;friend&rdquo;. With this a gap has a sensible default. A script that calculates yesterday&rsquo;s orders if you say nothing, and any other day if you give it one, is pleasant to use. A script that fails if you say nothing is not.</p>
{note('Always quote "$1" and "$@". Without quotes a file name like My Report.pdf becomes two words, and an empty argument disappears completely.', 'warn')}
<h3>What happens if somebody fills the form in wrongly</h3>
<p>A good form says what is missing. &ldquo;Please enter the date of birth.&rdquo; A bad one comes back three weeks later. For scripts this means: at the very beginning check whether everything that you need is there. If not, print one line saying how the script is to be called, and stop. Two or three lines, and they save everyone who comes after you from having to read the source. You will see how that is done in the next lesson, in the little script called <code>check.sh</code>.</p>
''', kw=['arguments', 'positional parameters', '$1', '$0', '$#', '"$@"', '"$*"', 'shift', '${1:-default}', 'quoting arguments'])

K.lesson('status', 'Exit status: how scripts say yes or no', f'''
<h3>Thumb up, thumb down</h3>
<p>A diver under water cannot speak. When he surfaces, he makes a sign to the people in the boat: everything all right, or not. The people in the boat do not need any more than that. Depending on the sign they pull him in or jump in themselves.</p>
<p>Every command makes this sign when it surfaces. It is a number between 0 and 255, and <code>0</code> means all right. You met this in the chapter on pipes. Now you are on the other side. You are writing the script, and so you decide what sign it makes.</p>
{table(['Status', 'Usual meaning'], [
    ['0', 'success'],
    ['1', 'general failure (grep: no line matched)'],
    ['2', 'wrong usage, for example a bad option'],
    ['126', 'found but not executable (no x bit)'],
    ['127', 'command not found'],
    ['128 + N', 'killed by signal N, for example 130 after Ctrl+C']])}
{run('Reading and setting exit statuses', """ls notes.txt; echo "status $?"
ls nothere; echo "status $?"
grep -q milk notes.txt; echo "grep found it: status $?"
grep -q pizza notes.txt; echo "grep found nothing: status $?"
nosuchcmd; echo "status $?"
cat > check.sh <<'EOF'
#!/bin/bash
if [ $# -eq 0 ]; then
  echo "usage: $0 FILE" >&2
  exit 2
fi
echo "checking $1"
EOF
bash check.sh; echo "status $?"
bash check.sh notes.txt; echo "status $?"
mkdir -p backup && cp notes.txt backup/ && echo "copied"
cd nowhere || echo "could not enter nowhere\"""", note='ls notes.txt prints the file name and succeeds. grep -q prints nothing and only sets the status. check.sh writes its usage message to stderr with >&2 and exits with 2. && runs the next command only after a success, || only after a failure.')}
<p>The first pairs show how other commands do it. <code>ls</code> on something that does not exist gives 2. <code>grep</code> gives 0 if it has found something and 1 if not, and with <code>-q</code> it does not say a word. It only makes the sign. A grep that is silent looks useless and is one of the best questions that you can ask in a script.</p>
<p>Then comes <code>check.sh</code>. Read it slowly, because its first four lines belong in almost every script that you will ever write. If the number of arguments is zero, print one line about how it is used. This line goes to <code>&gt;&amp;2</code>, that is, into the second chute, the one for messages, so that it does not end up in the results. Then <code>exit 2</code>, the sign for &ldquo;you have used me wrongly&rdquo;.</p>
<p>And with this the script becomes a good citizen. It can be used by others. cron can see whether it worked. A second script can write <code>check.sh file &amp;&amp; next step</code>. If your script were always to say 0, even when something had gone wrong, everybody who builds on it would be building on sand.</p>
<p>If you do not write an <code>exit</code>, the script takes the sign of its last command. That is often right and sometimes nonsense. If the last line is <code>echo "finished"</code>, the script always reports success, since echo always succeeds, even if everything before it has failed. This is worth a second thought.</p>
{note('Test a status right after the command. Even echo changes $?, so save it first if you need it twice: rc=$?.', 'tip')}
<p>This tip about <code>$?</code> catches out even experienced people. <code>$?</code> always belongs to the last command. If you first print it and then want to test it, then what you are testing is the status of the printing. It is like a mailbox in which there is only ever one letter. If you want to keep it, take it out: <code>rc=$?</code>.</p>
''', kw=['exit status', 'exit code', '$?', 'exit', 'return code', '0 means success', '127', '126', '&&', '||', 'usage message'])

K.lesson('io', 'Talking to the user: echo, printf, read and here documents', f'''
<h3>Asking and telling</h3>
<p>A script can talk to you. It can say something, with <code>echo</code> or <code>printf</code>. It can ask something, with <code>read</code>.</p>
{cmdtable([
    ('echo "text"', 'Print a line (-n no newline, -e turns escape codes into characters)', 'echo "Done in $SECONDS s"'),
    ('printf FORMAT ARGS', 'Formatted output, the portable choice', "printf '%-8s %5.1f\\n' Asha 91.5"),
    ('echo "msg" >&2', 'Write an error or progress message to stderr', 'echo "error: no such file" >&2'),
    ('read -r VAR', 'Read one line from the keyboard (or stdin) into VAR', 'read -r answer'),
    ('read -r -p "Name: " VAR', 'Show a prompt first', 'read -r -p "Continue? [y/N] " ok'),
    ('read -r A B REST', 'Split the line into words, the last variable gets the rest', 'read -r first last <<< "Asha Rao"'),
    ('cat <<EOF ... EOF', 'A here document: many lines of text, $variables expanded', 'cat <<EOF > report.txt'),
    ("cat <<'EOF' ... EOF", 'Quoted end word: text is taken literally', "cat <<'EOF' > script.sh")])}
{run('Output and input in scripts', """printf '%-8s|%6s|%s\\n' name score grade
printf '%-8s|%6.1f|%s\\n' Asha 91.5 A Ravi 78 B
read -r first last <<< "Asha Rao"
echo "first=$first last=$last"
read -r -p "Your city: " city <<< "Pune"
echo "city=$city"
user=$USER
cat <<EOF
Report for $user
Files here: $(ls | wc -l)
EOF
cat <<'EOF'
Nothing is expanded here: $user $(date)
EOF""", note='printf reused its format for the second pair of values. read takes its input from a here string here, and with no terminal attached the -p prompt is not shown. The first here document expanded the variable and the command, the quoted EOF kept the text exactly.')}
<p>Take <code>echo</code> for simple sentences. Take <code>printf</code> as soon as something has to stand in columns or a number needs a fixed number of decimal places. <code>%-8s</code> means a text in a field eight characters wide, aligned to the left. <code>%6.1f</code> means a number in a field six wide with one decimal place. You know these signs from awk already. They are the same ones.</p>
<p>A peculiarity can be seen in the second command: printf was given one pattern and two sets of values. It simply used the pattern twice. That is practical and sometimes a surprise.</p>
<p><code>read</code> takes in one line. If you give it one name, it puts the whole line in there. If you give it several, it distributes the words, and the last gets everything that is left over. Always write <code>-r</code> with it. Without it read interprets backslashes, and paths from Windows come out crippled.</p>
<p>With a here document you write several lines at once. You know it from the chapter on redirection. In scripts it is the most readable way to print a longer help text or to create a file.</p>
<h3>Ask only when somebody is there</h3>
<p>A script that asks questions is pleasant as long as a person is sitting in front of it. If it is started at night by cron, nobody answers. It waits until morning, or it breaks off. So it is better to take what you need as arguments, and to ask only if something is missing and if there really is a terminal there. You can find out with <code>[ -t 0 ]</code>: is chute number 0 connected to a person.</p>
<p>And with dangerous questions let &ldquo;no&rdquo; be the default. <code>Continue? [y/N]</code>, with a capital N, means: anybody who only presses Enter has said no. The person at the keyboard is often in a hurry and is thinking about something else. The form should be on their side.</p>
{lab('Write your first scripts', [
    ('Create <code>hi.sh</code> whose first line is <code>#!/bin/bash</code> and second line is <code>echo "Hi, $1"</code>.', "printf '#!/bin/bash\\necho \"Hi, $1\"\\n' > hi.sh", [{'has': ['hi.sh', '#!/bin/bash']}, {'has': ['hi.sh', 'echo "Hi, $1"']}]),
    ('Make <code>hi.sh</code> executable for everyone.', 'chmod +x hi.sh', [{'mode': ['hi.sh', '755']}]),
    ('Run it with its path and the argument Asha.', './hi.sh Asha', [{'cmd': r'^\./hi\.sh'}, {'out': '^Hi, Asha$'}]),
    ('Run it through bash with the argument Ravi.', 'bash hi.sh Ravi', [{'cmd': r'^bash\s+hi\.sh'}, {'out': '^Hi, Ravi$'}]),
    ('Run a command that does not exist, then print the exit status.', 'nosuchcmd; echo $?', [{'out': '^127$'}]),
    ('Create <code>count.sh</code> that prints <code>$# args: $@</code>, then run it with bash and the arguments a, "b c" and d.', "printf '#!/bin/bash\\necho \"$# args: $@\"\\n' > count.sh && bash count.sh a \"b c\" d", [{'out': '^3 args: a b c d$'}]),
    ('Read the words <code>Asha Rao</code> from a here string into the variables first and last.', 'read -r first last <<< "Asha Rao"', [{'env': ['first', 'Asha']}, {'env': ['last', 'Rao']}])])}
<h3>A second example: closing up at the pottery</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a pottery in Bolesławiec there is a computer that records the temperatures of the kiln. In the evening somebody has to do five things: copy the day&rsquo;s measurements into the archive, compress them, look at how much space there is, write one line in the logbook, and clear the screen of the measuring program. For two years there was a sheet of paper hanging beside the computer with the commands on it, nine lines long.</p>
<p>Ania, who works there on Saturdays, one day copies the nine lines into a file, puts <code>#!/bin/bash</code> on top, and calls it <code>evening.sh</code>. It already works. In the next few weeks it grows. In the first she notices that it fails if somebody has already run it. So: if the archive of today is already there, say so and stop. In the second somebody calls it with yesterday&rsquo;s date, because they forgot in the evening. So: <code>day=${{1:-$(date +%F)}}</code>, take the date that is given, and otherwise today. In the third the disk is full, and nobody notices it for days. So: at the end <code>exit 1</code>, and a line in red.</p>
<p>The script has thirty lines now. Nobody planned it. It grew along the mistakes, and each line is the answer to an evening on which something went wrong. The sheet of paper is still hanging there. On it now stands one line.</p>
''', kw=['echo', 'printf', 'read', 'read -p', 'read -r', 'stderr', '>&2', 'here document', '<<EOF', "<<'EOF'", 'here string', 'prompt'])

K.lesson('levels', 'First scripts from school to research', f'''
<h3>What the computer really does</h3>
<p>If you type <code>./greet.sh</code>, the shell makes a copy of itself, as you know from the chapter on processes. The copy asks the kernel to run the file. The kernel looks at the first two bytes. In a compiled program there would be a different signature there. Here it finds <code>#!</code>, reads <code>/bin/bash</code> and starts that, with the name of your file as an argument. bash opens it and begins to read.</p>
<p>It reads line by line and does not look at the whole beforehand. From this follow two things. A typing error in line 90 only comes to light when line 90 is reached, and by then the first 89 have been carried out. And you should not change a script while it is running. bash goes on reading at the place where it had stopped, and if you have inserted something further up, that is suddenly the middle of a word.</p>
<p>With <code>bash -n script.sh</code> you have the whole thing read without anything being carried out. Mistakes in the grammar come to light in this way. And with <code>bash -x script.sh</code> you see every line before it is carried out, with all the variables filled in. If you do not understand why something is happening, this is the first thing you should do.</p>
{ladder(
    '<p>A script is a list of commands saved in a file. The first line says which program runs it. Arguments come in as $1, $2, and the script answers with an exit status, where 0 means it worked.</p>',
    '<p>When you run ./greet.sh, the kernel’s execve() sees the two bytes #! at the start, reads the interpreter path and runs it with the script path as an argument, as if you typed /bin/bash ./greet.sh. The shell then parses the file line by line, so a syntax error late in the file appears only when that line is reached. Exit statuses are 8 bits, so exit 256 becomes 0.</p>',
    '<p>The #! line allows one optional argument and is limited in length (256 bytes on current Linux). #!/usr/bin/env bash finds bash through PATH, which helps on systems where bash lives elsewhere, at the cost of trusting PATH. POSIX sh scripts run on any Unix (dash, busybox ash, ksh), while bash scripts may use arrays, [[ ]] and other extensions. Tools such as ShellCheck read scripts statically and warn about unquoted variables, missing exit checks and portability problems.</p>',
    '<p>Studies of real shell scripts (for example the Smoosh formal semantics of POSIX shell, POPL 2020, and work on static analysis of Dockerfiles and CI scripts) show how hard the shell language is to analyse: word splitting and expansion depend on runtime values. Projects such as Oil and NGS design new shells that keep compatibility while removing these traps.</p>')}
{scene('the morning report', '<p>An analyst runs the same five commands every morning to count yesterday’s orders from a log. She writes them into <code>orders.sh</code>, takes the date as <code>$1</code> with today as the default, prints a usage line to stderr and exits with 2 when the log is missing. Now <code>./orders.sh 2026-11-22</code> gives the answer in a second, and the team’s dashboard calls the same script.</p>')}
<h3>A wrong belief: a proper script must be long and clever</h3>
<p>The best scripts are short and boring. They do one thing, they say clearly what they need, and they make the right sign at the end. Nobody has ever complained that a script was too easy to understand. If yours has two hundred lines and calculates things with nested structures, then it probably wants to be a Python program, and you should let it. For three to fifty lines that mainly call other programs, there is nothing better than the shell.</p>
<h3>What you should take with you</h3>
<ul><li>A script is a text file with commands. The first line <code>#!/bin/bash</code> says who reads it.</li><li><code>chmod +x</code> once, then <code>./name</code>. With <code>bash name</code> it works without this too.</li><li><code>$1</code>, <code>$2</code> are the gaps, <code>$#</code> their number, <code>"$@"</code> all of them. <code>${{1:-default}}</code> fills an empty one.</li><li>At the beginning check whether everything is there. If not, one line to <code>&gt;&amp;2</code> and <code>exit 2</code>.</li><li><code>exit 0</code> means success. Everything that builds on your script relies on it.</li></ul>
<p>Something for today: take the three commands that you typed most often this week. <code>history</code> tells you. Write them into a file, put the shebang on top and a comment under it, and run it. Then make a gap in it, with a sensible default. If you use it again tomorrow without thinking about it, you have written your first real script.</p>
''', kw=['execve', 'shebang internals', '#!/usr/bin/env bash', 'POSIX sh', 'dash', 'ShellCheck', 'exit status range', 'portability', 'Smoosh', 'Oil shell'])

K.quiz('e', 'What must the first line of a bash script be?', ['# bash', '#!/bin/bash', '//bash', 'run bash'], 1, 'Hash bang.', 'The shebang names the interpreter.')
K.quiz('e', 'You wrote backup.sh. Which command makes it executable?', ['chmod +x backup.sh', 'exec backup.sh', 'chown +x backup.sh', 'run backup.sh'], 0, 'Change mode.', 'chmod +x adds execute permission.')
K.quiz('e', 'Why do you type ./backup.sh and not just backup.sh?', ['./ makes it faster', 'The current folder is not in PATH', './ means run as root', 'It is a typing habit only'], 1, 'Command search.', 'bash only searches PATH for names without a slash.')
K.quiz('e', 'What does exit status 0 mean?', ['Failure', 'Success', 'Not found', 'Killed'], 1, 'Zero is good.', 'In the shell, 0 means success.')
K.quiz('m', 'A script is run as ./s.sh a "b c" d. What is $#?', ['3', '4', '5', '2'], 0, 'Quotes keep words together.', 'a, b c and d are three arguments.')
K.quiz('m', 'Which passes all arguments on unchanged, even ones with spaces?', ['$*', '$@', '"$@"', '"$*"'], 2, 'Quoted at sign.', '"$@" keeps each argument as its own word.')
K.quiz('m', 'What does name=${1:-guest} do?', ['Always sets guest', 'Uses $1, or guest when $1 is empty or unset', 'Deletes $1', 'Fails without $1'], 1, 'Default value.', ':- supplies a default.')
K.quiz('m', 'How should a script print an error message?', ['echo "error" > error', 'echo "error" >&2', 'print error', 'echo -e error'], 1, 'Stream 2.', '>&2 sends the message to stderr.')
K.quiz('m', 'Which runs a script inside the current shell, so its variables stay?', ['bash s.sh', './s.sh', 'source s.sh', 'exec s.sh'], 2, 'Load it here.', 'source (or .) runs the file in the current shell.')
K.quiz('h', 'What is the difference between <<EOF and <<\'EOF\'?', ['None', 'Quoted EOF stops $variables and $(commands) from expanding', 'Quoted EOF adds a newline', 'Unquoted EOF is not allowed'], 1, 'Literal text.', 'Quoting the end word makes the here document literal.')
K.quiz('h', 'A script ends with exit 300. What status does the caller see?', ['300', '44', '255', '0'], 1, '8 bits.', '300 mod 256 = 44.')
K.quiz('h', 'Your script uses [[ ]] and arrays but starts with #!/bin/sh. What happens on Ubuntu?', ['Works the same', 'dash runs it and the bash features fail', 'It runs as root', 'It is converted to bash'], 1, 'sh is dash there.', 'Use #!/bin/bash for bash features.')
K.quiz('x', 'What does the kernel do with the line #!/usr/bin/env bash?', ['Ignores it', 'Runs /usr/bin/env with bash and the script path, and env finds bash in PATH', 'Runs bash from /usr/bin/env/bash', 'Compiles the script'], 1, 'execve and the interpreter line.', 'env searches PATH for bash, then runs it on the script.')

K.calc('e', 'A script is run as ./s.sh one two three four. What is $#?', '4', 'Count words after the name.', ['Words after ./s.sh: one, two, three, four.', '$0 is not counted.', eq('4')], check=4)
K.calc('e', 'After one shift in that script, how many arguments are left?', '3', 'shift drops one.', ['Before: 4.', 'shift removes $1.', eq('4 − 1 = 3')], check=3)
K.calc('m', 'A command was killed by Ctrl+C (SIGINT, signal 2). What does $? show?', '130', '128 plus the signal.', ['Signal deaths add 128.', '128 + 2.', eq('130')], check=130)
K.calc('m', 'printf repeats its format. With the format "%s-%s" plus a newline code and the values a b c d, how many lines are printed?', '2', 'Two values per line.', ['The format uses 2 arguments.', '4 arguments ÷ 2 per line.', eq('2 lines: a-b and c-d')], check=2)
K.calc('m', 'A script takes ${12}. How many arguments must be given at least for it to be non-empty?', '12', 'Position 12.', ['${12} is the twelfth argument.', 'Fewer arguments leave it empty.', eq('12')], check=12)
K.calc('h', 'exit 513 is used in a script. What status does the parent see?', '1', 'Only 8 bits survive.', ['Statuses are taken mod 256.', '513 = 2 × 256 + 1.', eq('1')], check=1)

K.must('Script basics', 'First line #!/bin/bash, then chmod +x and run with ./name.sh. bash name.sh needs no x bit, source runs it in the current shell.')
K.must('Arguments', '$0 name, $1..$9 and ${10}, $# count, "$@" all as separate words, shift moves them down, ${1:-default} for a fallback.')
K.must('Exit status', '0 is success. $? holds the last status. exit N ends the script. 127 not found, 126 not executable, 128+N killed by signal N.')
K.must('Output', 'printf for exact formats, echo for simple lines, errors to stderr with >&2.')
K.must('Input', 'read -r VAR (add -p "prompt"), read -r a b rest splits words. Here documents: <<EOF expands, <<\'EOF\' keeps text literal.')

T = K.topic(
    slug='first-scripts', topic='first-scripts',
    step=(1, 'Writing scripts', 'lx-script-1', 'Turn commands into reusable scripts: the shebang, arguments, exit statuses, input and output, and how the shell expands every word.', 'Intermediate'),
    title='Your first shell scripts', short='First scripts', badge='1.1', minutes=45, added='2026-11-23',
    lead='Write a script, make it executable and run it four different ways, read arguments with $1 and "$@", report success or failure with exit statuses, and talk to the user with printf, read and here documents.',
    desc='What a script is, the shebang line and chmod +x, ./script versus bash script versus source versus PATH, comments, positional parameters $0 $1 ${10} $# "$@" "$*" and shift, default values, exit statuses, $?, exit, && and ||, echo and printf, stderr with >&2, read with -r and -p, here documents and here strings, and how the kernel runs a #! file.',
    summary='Shebang and chmod +x, arguments and "$@", exit statuses, printf, read and here documents.',
    keywords=['shell script', 'bash script', 'shebang', 'chmod +x', 'arguments', '$1', '"$@"', 'exit status', '$?', 'printf', 'read', 'here document'],
    recap='<p>A script is a file of commands with #!/bin/bash on top. Arguments arrive as $1, $2 and "$@", the script answers with an exit status (0 is success), and printf, read and here documents handle output and input.</p>')
