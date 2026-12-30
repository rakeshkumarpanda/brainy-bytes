# Shell scripting 2.1: decisions. if, then, elif, else and fi with any command as the condition, test and [ ] with
# file, string and number operators and their argument-count rules, [[ ]] with patterns, =~ and BASH_REMATCH, (( ))
# for numbers, && and || chains, and case with patterns, |, ;;, ;& and ;;&. Sources: bash(1) sections Compound
# Commands (if, case, [[ ]], (( ))), CONDITIONAL EXPRESSIONS, ARITHMETIC EVALUATION and the test builtin, the GNU
# Bash Reference Manual 3.2.5.2 and 6.4, and POSIX test(1).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq, flow
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('if', 'if, elif and else: decisions by exit status', f'''
<h3>Look out of the window before you go</h3>
<p>Before leaving the house you look out of the window. If it is raining, you take the umbrella. If it is not raining but the sky is grey, you put it in the bag to be on the safe side. Otherwise you leave it at home. You do this without thinking, and still it is a small program with three branches.</p>
<p>Up to now your scripts have been like a tram: from the first line to the last, always the same way. With <code>if</code> they get points at which they can turn off. &ldquo;If this file exists, read it, otherwise say so.&rdquo;</p>
{shape('if, elif and else', """if COMMAND; then
  ...            # runs when COMMAND exits with 0
elif OTHER; then
  ...            # runs when COMMAND failed and OTHER succeeded
else
  ...            # runs when everything above failed
fi""")}
<p>Read it aloud: &ldquo;if this succeeds, then do that, elif that succeeds, then the other, else the last.&rdquo; At the end stands <code>fi</code>, and that is if written backwards. Somebody in the seventies thought that was funny, and it has remained.</p>
<p>Now to the peculiarity that confuses everyone who already knows another programming language. In other languages an <code>if</code> asks: is this true. In the shell it asks: has this command worked. After <code>if</code> there stands a completely normal command. It is carried out, and depending on the sign that it makes at the end, 0 or not 0, the path goes one way or the other.</p>
<p>That sounds like a small thing, and it makes the whole matter astonishingly simple. Every command that you know is already a condition.</p>
<p>You can see the same thing as a road map in the four small animations that follow. They show a simple if, one with an otherwise, a whole staircase of questions, and finally an if inside another if. At each fork take a guess which road will turn green.</p>
{flow('bash', 'cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested')}
{run('Any command can be the condition', """if grep -q apple fruits.txt; then
  echo "we have apples"
fi
if ! grep -q pear fruits.txt; then
  echo "no pears today"
fi
if mkdir reports 2>/dev/null; then
  echo "made reports"
else
  echo "reports already exists"
fi
mkdir reports 2>/dev/null && echo "made it" || echo "could not make it"
count=$(grep -c apple fruits.txt)
if [ "$count" -ge 3 ]; then
  echo "plenty: $count"
elif [ "$count" -ge 1 ]; then
  echo "a few: $count"
else
  echo "none"
fi""", note='grep -q gives only a status, which is perfect for if. ! turns success into failure and back. The second mkdir failed because the folder now exists. The fruit list has the word apple on 3 lines, so the first branch ran.')}
<p><code>if grep -q apple fruits.txt</code> says: &ldquo;if grep finds an apple&rdquo;. <code>if ! grep -q pear</code> says: &ldquo;if it finds no pear&rdquo;. <code>if mkdir reports</code> says: &ldquo;if creating the folder works&rdquo;. The third is particularly elegant. It does the thing and asks at the same time whether it was successful. You do not first have to check whether the folder is there and then create it. Between the checking and the creating somebody else could have been quicker.</p>
<p>The last block is a proper little staircase. How many apples. Three or more, &ldquo;plenty&rdquo;. Otherwise at least one, &ldquo;a few&rdquo;. Otherwise &ldquo;none&rdquo;. The questions are asked from top to bottom, and at the first yes it is over. That is why the strictest one has to stand at the top. If you first asked for &ldquo;at least one&rdquo;, you would never get to &ldquo;plenty&rdquo;, because three is also at least one.</p>
{note('a && b || c is not a full if. If b itself fails, c runs too. Use a real if when the middle command can fail.', 'warn')}
<p>This note describes a trap that looks harmless. <code>a &amp;&amp; b || c</code> reads like &ldquo;if a, then b, otherwise c&rdquo;. In truth it means: &ldquo;do c if anything before it has failed.&rdquo; If a succeeds and b fails, c is carried out as well. For a short message that does not matter. If c is &ldquo;delete everything again&rdquo;, it does.</p>
''', kw=['if', 'then', 'elif', 'else', 'fi', 'condition', 'exit status', 'grep -q', '! negation', '&& ||', 'if statement'])

K.lesson('test', 'test and [ ]: files, strings and numbers', f'''
<h3>The clerk with the square brackets</h3>
<p>Often you do not want to run a command but simply know something. Is this file there. Is this number greater than ten. Is this text empty. For such questions there is a command of its own. It is called <code>test</code>, and it does nothing but look and then raise or lower its thumb.</p>
<p>Nobody writes it like that, though. It has a second name, and this name is <code>[</code>. An opening square bracket. That is no typing error. On your disk there really is a program that is called <code>[</code>. As a last argument it insists on a <code>]</code>, so that it looks nice.</p>
<p>As soon as you have grasped this, you no longer have to remember the most annoying rule of the shell. You can work it out. Between a command and its arguments there is a space, always. You would not write <code>lsnotes.txt</code> either. So it is <code>[ -f notes.txt ]</code>, with a space after the opening bracket and one before the closing one.</p>
{table(['Group', 'Operator', 'True when'], [
    ['Files', '<code>-e f</code>, <code>-f f</code>, <code>-d f</code>, <code>-L f</code>', 'f exists, is a regular file, is a folder, is a symbolic link'],
    ['Files', '<code>-r f</code>, <code>-w f</code>, <code>-x f</code>, <code>-s f</code>', 'you may read, write or run f, f is not empty'],
    ['Files', '<code>a -nt b</code>, <code>a -ot b</code>', 'a is newer than b, older than b'],
    ['Strings', '<code>-z s</code>, <code>-n s</code>', 's is empty, s is not empty'],
    ['Strings', '<code>a = b</code>, <code>a != b</code>', 'the texts are equal, not equal'],
    ['Numbers', '<code>-eq -ne -lt -le -gt -ge</code>', 'equal, not equal, less, less or equal, greater, greater or equal'],
    ['Combine', '<code>! expr</code>, <code>[ a ] && [ b ]</code>, <code>[ a ] || [ b ]</code>', 'not, and, or (prefer && and || between two tests to -a and -o)']])}
<p>There are three families, and it is worth keeping them apart. Files: is it there, is it a folder, may I read it, is it not empty. Texts: equal, unequal, empty. Numbers: and these have letters instead of signs, <code>-eq</code> for equal, <code>-lt</code> for less than, <code>-gt</code> for greater than.</p>
<p>Why do numbers need letters? Because the usual signs were already taken. <code>&gt;</code> is an arrow into a file, remember. If you write <code>[ 9 &gt; 10 ]</code>, the shell does not compare anything. It runs <code>[ 9 ]</code> and puts the output into a file called <code>10</code>. The test even succeeds, because 9 is not an empty text. And in your folder a strange small file is now lying around. Many people have such a file and do not know where it comes from.</p>
{run('Tests, run for real', """[ -f notes.txt ] && echo "notes.txt is a file"
[ -d logs ] && echo "logs is a folder"
[ -x notes.txt ] || echo "notes.txt is not executable"
n=12
[ "$n" -gt 10 ]; echo "12 > 10: status $?"
[ "$n" -lt 10 ]; echo "12 < 10: status $?"
[ "10" = "10.0" ]; echo "string 10 = 10.0: status $?"
[ 10 -eq 10 ]; echo "number 10 -eq 10: status $?"
empty=""
[ -z "$empty" ] && echo "empty is empty"
[ $empty = yes ]
[ "$empty" = yes ]; echo "quoted: status $?"
[ "$n" -gt 10 ] && [ "$n" -lt 20 ] && echo "between 10 and 20"
[ abc -eq 1 ]""", note='= compares text, so 10 and 10.0 differ, while -eq compares numbers. The unquoted empty variable vanished, so test saw only = yes and complained. With quotes it worked and simply returned 1. Status 2 means test itself could not understand the question.')}
<p>Take the two tests with 10. As text, <code>10</code> and <code>10.0</code> are different. As a number, they would be equal. It is the same with a postcode: 01067 and 1067 are the same number and two different places. So before you compare, ask yourself whether you mean the appearance or the value.</p>
<p>Then the one with the error message: <code>[ $empty = yes ]</code>. The variable was empty and had no quotation marks. In the last chapter you saw what happens to it. It disappears without a trace. What reached the command was <code>[ = yes ]</code>. It sees an equals sign and nothing in front of it, and says in its language &ldquo;unary operator expected&rdquo;. With quotation marks an empty envelope is there, and the comparison has two sides again.</p>
{play('lx-test')}
<p>The animation shows precisely this. You set the variables and type a test, and it shows you what really arrives at the command, counted word by word. Do it with an empty variable, once with and once without quotation marks. Then with one that contains two words.</p>
{note('Write [ "$x" = y ], always with quotes. Use = and != for text, -eq and -lt for whole numbers. [ 9 > 10 ] is not a comparison at all: it redirects output into a file called 10.', 'warn')}
<h3>The question before the deed, and its limit</h3>
<p>It is good practice to ask before you do something. Is the file there, before I read it. Is the folder writable. But notice that between asking and acting time passes. You look out of the window, it is dry, you go down four floors, and it is raining. In a script that is alone on a computer this hardly matters. On a server on which a hundred things are happening at once, the file may be gone when you want to open it. That is why the most robust scripts do both. They ask beforehand, so that they can give a good message, and they still check whether the deed has succeeded.</p>
''', kw=['test', '[ ]', '-f', '-d', '-e', '-z', '-n', '-eq', '-lt', '-gt', 'string comparison', 'number comparison', 'unary operator expected', 'file tests'])

K.lesson('dbl', 'The bash way: [[ ]] and (( ))', f'''
<h3>The newer counter</h3>
<p>At some point the inventors of bash had had enough of these traps and opened a new counter beside the old one. It has two square brackets, <code>[[ ... ]]</code>, and it is not a command any more. It belongs to the language itself. The shell therefore knows that this is a condition and does not cut anything up in there.</p>
{table(['', '[ ] (test)', '[[ ]]', '(( ))'], [
    ['What it is', 'a command, POSIX', 'a bash keyword', 'a bash keyword'],
    ['Empty unquoted variable', 'breaks the test', 'safe', 'counts as 0'],
    ['Text', '<code>=</code> <code>!=</code>', '<code>==</code> <code>!=</code> with patterns, <code><</code> <code>></code> sort order', 'not for text'],
    ['Regular expressions', 'no', '<code>=~</code>, groups in BASH_REMATCH', 'no'],
    ['Numbers', '<code>-lt -gt ...</code>', '<code>-lt -gt ...</code>', '<code>< > <= >= == !=</code>, <code>+ - * / % **</code>'],
    ['And, or', 'two tests with && ||', '<code>&&</code> <code>||</code> inside', '<code>&&</code> <code>||</code> inside']])}
<p>What does this give you? An empty variable no longer breaks anything. A text with spaces remains one text. You can write <code>&amp;&amp;</code> and <code>||</code> inside it. And on the right of <code>==</code> there may be a pattern, as with file names.</p>
<p>For numbers there is a third counter, <code>(( ... ))</code>. There you finally write as you did at school: <code>(( n &gt; 10 ))</code>. In there <code>&gt;</code> really is &ldquo;greater than&rdquo; and not an arrow.</p>
{run('Patterns, regular expressions and arithmetic', """empty=""
[[ $empty = yes ]]; echo "empty with [[ ]]: status $?"
file="holiday photo.JPG"
[[ $file == *.jpg ]] && echo "lower-case jpg" || echo "not *.jpg"
[[ ${file,,} == *.jpg ]] && echo "a jpg in any case"
[[ $file == "*.JPG" ]] || echo "a quoted pattern is plain text"
date="2026-11-23"
if [[ $date =~ ^([0-9]{4})-([0-9]{2})-([0-9]{2})$ ]]; then
  echo "year ${BASH_REMATCH[1]}, month ${BASH_REMATCH[2]}, day ${BASH_REMATCH[3]}"
fi
[[ apple < banana ]] && echo "apple sorts before banana"
n=17
(( n > 10 && n % 2 == 1 )) && echo "$n is big and odd"
(( n % 2 == 0 )); echo "is 17 even: status $?"
(( count = n * 2 )); echo "count=$count"
(( 0 )); echo "(( 0 )) gives status $?\"""", note='Inside [[ ]] the empty variable caused no error. Patterns after == are case sensitive, so the lower-cased copy ${file,,} matched. Quoting the right side turns the pattern into plain text. BASH_REMATCH holds the whole match at index 0 and each bracket group after it. (( )) can also assign, and a result of 0 means false.')}
<p>The first line is the one that failed in the last lesson. Here it works without quotation marks and calmly says no.</p>
<p>Then the photograph. <code>*.jpg</code> does not match <code>holiday photo.JPG</code>, since capitals and small letters are different. <code>${{file,,}}</code> makes everything small, and now it matches. This is a good example of how two small things that you have learned separately fit together.</p>
<p>The fourth line surprises people. If the pattern stands in quotation marks, it is no longer a pattern. Then the star is a star. This is logical when you think of the last chapter: quotation marks mean &ldquo;only text&rdquo;.</p>
<p>The date is the showpiece. <code>=~</code> compares with a regular expression. The three round brackets catch the year, the month and the day, and afterwards they lie ready in <code>BASH_REMATCH</code>. In a single line you have checked whether something looks like a date and taken it apart. But be careful with what has been checked: 2026-99-99 would also pass. The pattern knows the look of a date and not the calendar.</p>
<p>And at the end something that can really catch you out. <code>(( 0 ))</code> gives the status 1, &ldquo;no&rdquo;. In the arithmetic of the shell a result of zero means false. So the line <code>(( count++ ))</code> reports failure if count was 0. Normally nobody notices. If your script has been told to stop at every failure, and in the chapter on robust scripts you will do that, then it stops there, and you will search for a long time.</p>
{note('Use [[ ]] and (( )) in bash scripts. Use [ ] only when the script must run under plain sh (#!/bin/sh), because dash has no [[ ]].', 'tip')}
''', kw=['[[ ]]', '(( ))', 'pattern matching', '==', '=~', 'BASH_REMATCH', 'regular expression', 'arithmetic condition', 'string sort order', 'test vs [['])

K.lesson('case', 'case: choose by pattern', f'''
<h3>The post office sorter</h3>
<p>At the sorting table of a post office somebody stands in front of a wall of pigeonholes. A letter comes, he looks at the postcode, and it goes into a hole: beginning with 1, over there, beginning with 2, next to it. If he cannot read it at all, it goes into the box at the very bottom, &ldquo;please check&rdquo;. Nobody would formulate this work as &ldquo;if it begins with 1, then, otherwise if it begins with 2, then, otherwise if&rdquo;. You simply look at the holes.</p>
<p>For this there is <code>case</code>. One value, many holes, and the first one that fits gets it.</p>
{shape('case', """case "$answer" in
  y|yes|Y)  echo "go on" ;;
  n*|N*)    echo "stop" ;;
  "")       echo "no answer" ;;
  *)        echo "please answer y or n" ;;
esac""")}
<p>Every hole consists of a pattern, a closing bracket, what is to be done, and two semicolons for &ldquo;finished&rdquo;. The patterns are the same as with file names. With <code>|</code> a hole can have several labels. And <code>*)</code> right at the end is the box for everything that remains. At the bottom stands <code>esac</code>, case backwards. By now it will hardly surprise you.</p>
{play('lx-case')}
<p>In the animation you can type a value and see how the holes are tried from the top. Put the star at the very top once. After that nothing ever gets to the other holes. The order is not decoration. The special ones go to the top, the general ones to the bottom.</p>
<p>The next picture draws the same idea as a road with many exits. Only one of them is taken, and at the end all the roads meet again behind <code>esac</code>.</p>
{flow('bash', 'cf-switch')}
{run('case in a small service script', """cat > svc.sh <<'EOF'
#!/bin/bash
case "$1" in
  start)        echo "starting the service" ;;
  stop)         echo "stopping the service" ;;
  restart)      echo "stopping"; echo "starting" ;;
  status|st)    echo "running" ;;
  *)            echo "usage: $0 {start|stop|restart|status}" >&2; exit 2 ;;
esac
EOF
bash svc.sh start
bash svc.sh st
bash svc.sh reload; echo "status $?"
for f in a.jpg b.TXT c.tar.gz notes; do
  case $f in
    *.jpg|*.png)   echo "$f: image" ;;
    *.[tT][xX][tT]) echo "$f: text" ;;
    *.tar.*)       echo "$f: archive" ;;
    *)             echo "$f: unknown" ;;
  esac
done
case abc in a*) echo "starts with a" ;;& *c) echo "ends with c" ;; esac""", note='The script picks one arm by its first argument, and the catch-all *) prints a usage message to stderr with status 2. With <code>;;&amp;</code> the second pattern was tested too, so both lines printed.')}
<p>The first script is the pattern of thousands of real ones. Whoever types <code>svc.sh start</code> gets one thing, whoever types <code>st</code> or <code>status</code> gets another, and whoever types nonsense gets a line saying what is possible, in the message channel and with status 2. The last one is what matters. A script that says nothing at all when it is used wrongly is worse than one that complains.</p>
<p>In the loop underneath, files are sorted by their ending. Notice <code>[tT][xX][tT]</code>: a set of brackets for each letter, so that capital and small letters fit.</p>
{table(['Arm ending', 'Effect'], [
    ['<code>;;</code>', 'stop after this arm (the normal case)'],
    ['<code>;&</code>', 'also run the next arm without testing its pattern (bash 4 and later)'],
    ['<code>;;&</code>', 'keep testing the following patterns and run any that match (bash 4 and later)']])}
<p>You will need the two rare endings perhaps once a year. In the last line of the box you see one of them: with <code>;;&amp;</code> the search goes on after a hit, and so two holes match one value.</p>
{lab('Make decisions', [
    ('Set the variable n to 15.', 'n=15', [{'env': ['n', '15']}]),
    ('With [ ] and -gt, print yes only when n is greater than 10.', '[ "$n" -gt 10 ] && echo yes', [{'cmd': r'\[\s.*-gt'}, {'out': '^yes$'}]),
    ('Print found only when notes.txt is a regular file.', '[ -f notes.txt ] && echo found', [{'cmd': r'-f\s+notes\.txt'}, {'out': '^found$'}]),
    ('In one line, set file to photo.jpg and use [[ ]] with the pattern *.jpg to print image.', 'file=photo.jpg; [[ $file == *.jpg ]] && echo image', [{'cmd': r'\[\['}, {'out': '^image$'}]),
    ('With (( )) and the remainder operator, print odd when n is odd.', '(( n % 2 )) && echo odd', [{'cmd': r'\(\(.*%'}, {'out': '^odd$'}]),
    ('Write an if with elif and else that prints big when n is over 20, medium when it is over 10, and small otherwise.', 'if (( n > 20 )); then echo big; elif (( n > 10 )); then echo medium; else echo small; fi', [{'cmd': r'^\s*if\b.*\belif\b.*\belse\b'}, {'out': '^medium$'}]),
    ('Use case on $n so that two-digit numbers starting with 1 print teen and everything else prints other.', 'case $n in 1?) echo teen ;; *) echo other ;; esac', [{'cmd': r'^\s*case\b'}, {'out': '^teen$'}])])}
<h3>A second example: the barrier at the campsite</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a campsite on the lake of Ohrid there is a barrier with a keypad. Behind it is a tiny computer with a script. The first version was written by the nephew of the owner, with eleven ifs in one another. If somebody types their number, the barrier opens. Usually.</p>
<p>In July three complaints come. A guest types nothing and presses the key, and the barrier opens. A guest with the number 08 cannot get in, but one with 07 can. And the bakery van, which has been given the code <code>B12</code>, gets the message &ldquo;integer expression expected&rdquo;.</p>
<p>Biljana looks at it. The first: <code>[ $code = "" ]</code> without quotation marks, which for an empty input produces an error message, and the script goes on to the line at the bottom, and that one opens. The second: in <code>(( code &lt; 200 ))</code> a number with a zero at the front counts as an octal number, a system with only eight digits, and in it there is no 8. The third: <code>-lt</code> on something that is not a number.</p>
<p>She throws the eleven ifs away and writes a <code>case</code>. <code>"")</code> nothing, please type a code. <code>B[0-9][0-9])</code> suppliers, look in the list for suppliers. <code>[0-9]|[0-9][0-9]|[0-9][0-9][0-9])</code> guests, calculate with <code>10#$code</code>, which means &ldquo;read this in the system of ten&rdquo;. And <code>*)</code> at the end: unknown, stay closed, write a line in the log.</p>
<p>What is important is the last hole. In the old version the case that nobody had thought of led to open. In the new one it leads to closed. The other mistakes could be repaired. This one was a decision, and nobody had noticed that they had made it.</p>
''', kw=['case', 'esac', 'pattern', ';;', ';&', ';;&', '*)', 'catch-all', 'service script', 'start stop restart', 'usage message'])

K.lesson('levels', 'Decisions from school to research', f'''
<h3>Two kinds of brackets, seen from inside</h3>
<p>Why do quotation marks matter in <code>[ ]</code> and not in <code>[[ ]]</code>? <code>[</code> is a command. Before a command starts, the shell cuts up the line and then hands over the pieces. The command receives a list of words and has to guess from their number what was meant. One word: is it non empty. Two: is there an operator such as <code>-f</code> in front. Three: is there a comparison in the middle. If a variable has become two words or none, the number is wrong, and the guess fails.</p>
<p><code>[[</code> is read by the shell itself, before it cuts. It sees the structure as you wrote it. So nothing can fall apart. It is the difference between a telegram and a conversation.</p>
{ladder(
    '<p>if runs a command and checks whether it worked. [ ] asks a question about a file, some text or a number. case picks one action from a list of patterns. fi and esac close the blocks.</p>',
    '<p>The condition of if, while and until is a list of commands, and only the status of the last one counts. test decides by the number of arguments it receives, which is why unquoted empty variables break it. [[ ]] and (( )) are parsed by bash itself, so their contents are not split or globbed.</p>',
    '<p>Inside [[ ]], quoting the right side of == or =~ makes it literal text, so keep a regular expression in a variable, re="^[0-9]+$", and write [[ $x =~ $re ]]. The bash option nocasematch makes [[ ]] and case ignore letter case. A number in (( )) with a leading 0 is octal, so (( 08 )) is an error, while 10#08 forces base 10. errexit (set -e) ignores failures inside if conditions and in all but the last command of && and || lists.</p>',
    '<p>The POSIX test rules by argument count were written to make test predictable, but parsing operators and operands from the same words stays ambiguous, for example in [ "$a" = -n ]. Research on shell semantics such as Smoosh and studies of real-world scripts report condition errors and quoting mistakes among the most common bugs, and linters such as ShellCheck include dedicated checks (SC2070, SC2071, SC2086) for them.</p>')}
{scene('the deployment gate', '<p>A release script must stop when the disk is nearly full or when the branch is not main. It uses <code>[[ $(git branch --show-current) == main ]] || { echo "deploy only from main" >&2; exit 1; }</code> and <code>(( usage < 90 ))</code> on the percentage that df reports. A case statement maps the first argument to staging or production, with a usage message in the *) arm. Every rule is a single readable line, and a wrong value stops the deploy before anything changes.</p>')}
<h3>A wrong belief: <code>[[ ]]</code> is always better</h3>
<p>In a bash script it is. But there are other shells. In many small containers and on routers there is only a plain <code>sh</code>, and it does not know the double brackets. If a script begins with <code>#!/bin/sh</code> and contains <code>[[</code>, it works on your computer perhaps, and in the container you read &ldquo;not found&rdquo;. So decide with the first line. If it says bash, use the comfortable things. If it says sh, use only the plain ones, with quotation marks round everything. Do not mix them. Most of the trouble comes from scripts that have sh at the top and bash inside.</p>
<p>One more small rule helps with every condition, no matter in which brackets. Write it in such a way that the unusual case is dealt with first and leaves: &ldquo;if no file is given, message, exit&rdquo;. Then comes the next check, and then the next. What is left over at the bottom is the normal case, without any indentation. A script with five ifs inside one another cannot be understood by anyone. A script with five short checks at the top can be read like a list.</p>
<h3>What you should take with you</h3>
<ul><li><code>if</code> runs a command and asks whether it worked. Every command is a condition.</li><li><code>[</code> is a command. That is why it needs spaces and quotation marks.</li><li>Text with <code>=</code>, numbers with <code>-eq</code>, <code>-lt</code>, <code>-gt</code>. In <code>(( ))</code> you calculate as at school.</li><li><code>[[ ]]</code> is safer, knows patterns with <code>==</code> and regular expressions with <code>=~</code>. But only in bash.</li><li><code>case</code> for one value with many possibilities. The star at the end is for everything that you have not thought of.</li><li>Decide on purpose what happens in the unknown case. The safe side is usually &ldquo;no&rdquo;.</li></ul>
<p>Something for today: write a script that takes a file name and says whether it is a picture, a text, an archive or something else, with <code>case</code>. Then give it a name without an ending, one with capital letters, one with a space, and nothing at all. For each of the four decide first what it should say. Then look at what it does say.</p>
''', kw=['condition list', 'test argument count', 'regex in a variable', 'nocasematch', 'octal in (( ))', '10#08', 'set -e and if', 'ShellCheck', 'deployment check'])

K.quiz('e', 'Which word closes an if block?', ['end', 'done', 'fi', 'esac'], 2, 'if backwards.', 'if ... fi.')
K.quiz('e', 'What does if look at to decide?', ['The output of the command', 'The exit status of the command', 'The length of the line', 'The current folder'], 1, 'Status 0 is true.', 'if checks the exit status.')
K.quiz('e', 'Which test is true when notes.txt is a folder?', ['[ -f notes.txt ]', '[ -d notes.txt ]', '[ -x notes.txt ]', '[ -z notes.txt ]'], 1, 'd for directory.', '-d tests for a folder.')
K.quiz('e', 'Why is [-f notes.txt] wrong?', ['-f does not exist', '[ needs spaces around it because it is a command name', 'notes.txt needs quotes', 'It is correct'], 1, 'Spaces.', '[ is a command and must be its own word.')
K.quiz('m', 'Which compares two whole numbers?', ['[ "$a" = "$b" ]', '[ "$a" -eq "$b" ]', '[ "$a" == "$b" ]', '[ "$a" -n "$b" ]'], 1, 'Letters for numbers.', '-eq compares numbers.')
K.quiz('m', 'x is empty. What does [ $x = yes ] print?', ['nothing, status 1', 'an error: unary operator expected', 'yes', 'status 0'], 1, 'The variable vanished.', 'test sees only = and yes.')
K.quiz('m', 'Which test matches every name ending in .log?', ['[ $f = *.log ]', '[[ $f == *.log ]]', '[[ $f == "*.log" ]]', '(( f == *.log ))'], 1, 'Unquoted pattern in [[ ]].', '== in [[ ]] matches a pattern.')
K.quiz('m', 'After [[ 2026-11 =~ ^([0-9]+)-([0-9]+)$ ]], what is ${BASH_REMATCH[2]}?', ['2026', '11', '2026-11', 'empty'], 1, 'Second group.', 'Index 2 is the second bracket group.')
K.quiz('m', 'In case, which pattern catches every other value?', ['else)', 'default)', '*)', '?)'], 2, 'A star matches anything.', '*) is the catch-all arm.')
K.quiz('h', 'a && b || c. When does c run?', ['Only when a fails', 'When a fails or when b fails', 'Never', 'Always'], 1, 'Not a real if.', 'c runs after any failure of the && part.')
K.quiz('h', 'What does [ 9 > 10 ] do?', ['Compares 9 and 10', 'Runs [ 9 ] and writes its output to a file called 10', 'Gives a syntax error', 'Compares text'], 1, 'Redirection.', '> is a redirection outside [[ ]].')
K.quiz('h', 'Which arm ending tests the next patterns too?', ['<code>;;</code>', '<code>;&amp;</code>', '<code>;;&amp;</code>', '<code>&amp;&amp;</code>'], 2, 'bash 4.', '<code>;;&amp;</code> keeps testing.')
K.quiz('x', 'Why does (( 08 + 1 )) fail?', ['08 is too big', 'A leading 0 means octal, and 8 is not an octal digit', '(( )) cannot add', 'Spaces are wrong'], 1, 'Base 8.', 'Use 10#08 to force base 10.')

K.calc('e', 'n=7. What status does [ "$n" -gt 5 ] give?', '0', 'True gives 0.', ['7 > 5 is true.', 'True means status 0.', eq('0')], check=0)
K.calc('e', 'n=7. What status does (( n % 2 == 0 )) give?', '1', 'Is 7 even?', ['7 % 2 = 1.', '1 == 0 is false.', eq('false gives status 1')], check=1)
K.calc('m', 'n=17. What does (( n * 2 - 4 )) compute, and is it true?', '30', 'Times first.', ['17 × 2 = 34.', '34 − 4 = 30.', eq('30, not zero, so true')], check=30)
K.calc('m', 'x is empty. How many arguments does [ $x = yes ] give the [ command, counting the final ]?', '3', 'The empty variable vanishes.', ['Words after [: $x, =, yes, ].', '$x is empty and unquoted, so it disappears.', eq('=, yes and ] are 3')], check=3)
K.calc('m', 'A case has 5 arms and the value matches arms 2 and 4. How many arms run when every arm ends with <code>;;</code>?', '1', 'First match only.', ['Arm 2 matches first.', '<code>;;</code> stops the case.', eq('1 arm')], check=1)
K.calc('h', 'What is 10#010 + 010 in (( ))?', '18', 'One is base 10, one is octal.', ['10#010 is ten.', '010 is octal, which is 8.', eq('10 + 8 = 18')], check=18)

K.must('if', '<code>if CMD; then ...; elif CMD; then ...; else ...; fi</code>. The condition is a command, status 0 is true, ! reverses it.')
K.must('test and [ ]', 'Spaces inside the brackets. Files -e -f -d -r -w -x -s, text = != -z -n, numbers -eq -ne -lt -le -gt -ge. Quote every variable.')
K.must('[[ ]]', 'No splitting or globbing inside. == with an unquoted pattern, =~ with a regular expression and BASH_REMATCH, && and || inside.')
K.must('(( ))', 'Whole number maths with < > == % and friends. True when the result is not 0. A leading 0 means octal.')
K.must('case', '<code>case "$v" in pat1|pat2) ... ;; *) ... ;; esac</code>. First match wins. <code>;&amp;</code> falls through, <code>;;&amp;</code> keeps testing.')

T = K.topic(
    slug='conditions', topic='conditions',
    step=(2, 'Decisions and loops', 'lx-script-2', 'Let scripts choose and repeat: if, test, [[ ]], (( )) and case, then for, while and until loops over files, lines and numbers.', 'Intermediate'),
    title='Decisions: if, test and case', short='Decisions', badge='2.1', minutes=50, added='2026-11-23',
    lead='Make scripts decide: if with any command as the condition, test and [ ] for files, text and numbers, the safer [[ ]] and (( )), and case for choosing by pattern.',
    desc='if, then, elif, else and fi, exit status as the condition, ! to negate, && and || chains and their trap, test and [ ] with file, string and number operators and the argument-count rules, quoting inside [ ], [[ ]] with patterns, =~ and BASH_REMATCH, (( )) arithmetic conditions, octal numbers, and case with patterns, choices and the three kinds of arm ending.',
    summary='if and exit statuses, test and [ ], [[ ]] and (( )), and case.',
    keywords=['if', 'elif', 'test', '[ ]', '[[ ]]', '(( ))', 'case', 'condition', 'BASH_REMATCH', 'file test', 'string comparison', 'number comparison'],
    recap='<p>if runs a command and checks its exit status. [ ] tests files, text and numbers but needs quoted variables, [[ ]] adds patterns and regular expressions safely, (( )) does maths, and case picks the first matching pattern.</p>')
