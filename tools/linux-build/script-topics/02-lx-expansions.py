# Shell scripting 1.2: quoting and expansions. Backslash, single, double and $'...' quoting, the order of expansions
# (brace, tilde, parameter, arithmetic, command and process substitution, word splitting, pathname expansion, quote
# removal), parameter expansion operators, command substitution, arithmetic expansion, process substitution and IFS.
# Sources: bash(1) sections QUOTING and EXPANSION (Brace Expansion, Tilde Expansion, Parameter Expansion, Command
# Substitution, Arithmetic Expansion, Process Substitution, Word Splitting, Pathname Expansion, Quote Removal),
# the GNU Bash Reference Manual 3.1.2 and 3.5.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('quotes', 'Four ways to quote', f'''
<h3>The sentence without punctuation</h3>
<p>&ldquo;The teacher says the pupil is stupid.&rdquo; Put in two commas, and it is the other way round: &ldquo;The teacher, says the pupil, is stupid.&rdquo; Not one word has changed. Only the small signs between them have, and they decide who belongs to whom.</p>
<p>In the shell the small signs are the quotation marks. A space separates words from one another. A dollar sign fetches a value. A star becomes file names. That is what makes the shell so quick to use, and it is the reason why it sometimes does something quite different from what you meant. With quotation marks you say: here please not. This belongs together, and this is only text.</p>
{table(['Quoting', 'What it protects', 'Example', 'Gives'], [
    ['<code>\\x</code> backslash', 'the one next character', '<code>echo \\$5</code>', '$5'],
    ["<code>'...'</code> single quotes", 'everything inside, no exceptions', "<code>echo '$HOME *'</code>", '$HOME *'],
    ['<code>"..."</code> double quotes', 'spaces and wildcards, but $, backquote and backslash still work', '<code>echo "$HOME *"</code>', '/home/learner *'],
    ["<code>$'...'</code> ANSI-C quotes", 'like single quotes, but backslash codes become characters', "<code>echo $'a\\tb'</code>", 'a, a tab, b']])}
<p>There are four kinds, and you need two of them every day.</p>
<p>Double quotes are a transparent envelope. Everything in it stays together, including the spaces. But the shell can look inside, and it fills in the dollar signs. Single quotes are an opaque one. The shell does not look inside at all. What is in it comes out exactly the same.</p>
<p>The backslash protects only a single character, the next one. And the fourth form, <code>$'...'</code>, is for the rare cases in which you need a tab character or a line break in the middle.</p>
{run('Quoting, run for real', """name=Asha
echo Hello    $name    "and    $name"    'and $name'
echo "Price: \\$5, home: $HOME"
echo 'It'"'"'s here'
echo $'tab:\\there' $'two\\nlines'
file="My Report.txt"
touch "$file"
ls -l "$file"
ls $file""", note='Unquoted, the runs of spaces collapse because each space just separates words. Double quotes kept the spaces and expanded $name, single quotes kept $name as text. A single quote cannot appear inside single quotes, so the fourth line closes them, adds a double quoted one and opens them again. Without quotes, the file name became two arguments, My and Report.txt.')}
<p>Look closely at the first line. Between Hello and Asha stand four spaces, and only one comes out. The shell saw two words and the gap between them. How wide the gap was does not interest it. echo then receives two words and puts one space in between. In the double quotes the four spaces are part of the word and remain. In the single quotes the <code>$name</code> remains too.</p>
<p>The last command is the classic. The file is called <code>My Report.txt</code>. <code>ls "$file"</code> finds it. <code>ls $file</code> looks for two files, <code>My</code> and <code>Report.txt</code>, and finds neither.</p>
<p>Think about what would have happened with <code>rm</code> instead of <code>ls</code>, if there really had been a file called <code>My</code>. This is not a rare special case. It is the most frequent serious fault in shell scripts of all, and it costs two characters to avoid it.</p>
{note('Rule of thumb: put double quotes around every $variable and $(command), unless you really want the result split into words. Use single quotes for text that must stay exactly as typed, such as awk and sed programs.', 'tip')}
''', kw=['quoting', 'single quotes', 'double quotes', 'backslash', "$'...'", 'ANSI-C quoting', 'escape', 'spaces in file names', 'quote a variable'])

K.lesson('order', 'The order of expansions', f'''
<h3>First the shopping list, then the recipe, then the stove</h3>
<p>Anyone who cooks does things in a certain order. First wash the vegetables, then cut them, then fry them. If you fry first and wash afterwards, it does not work, even though each step was carried out correctly.</p>
<p>Between the moment in which you press Enter and the moment in which the command starts, the shell has a good deal to do with your line. It carries out six steps, always in the same order. Most puzzles of the shell are solved once you know this order.</p>
{steps('What bash does to every command line', [
    '<b>Brace expansion</b>: {a,b} and {1..3} make several words. Pure text, nothing is looked up yet.',
    '<b>Tilde expansion</b>: ~ at the start of a word becomes a home folder.',
    '<b>Parameter, arithmetic and command substitution</b> (and process substitution), from left to right: $name, ${...}, $((...)), $(...), <(...).',
    '<b>Word splitting</b>: unquoted results of the previous step are split at the characters in $IFS (space, tab and newline by default).',
    '<b>Pathname expansion</b>: unquoted words with * ? or [ ] become the matching file names.',
    '<b>Quote removal</b>: the quote characters that are left are removed. The command starts with what remains.'])}
<p>You do not have to learn it by heart. Remember the core of it: braces first, then the dollar signs, then cutting up, then the stars. The braces come so early that they do not yet know what is in the variables. The stars come so late that they also apply to what came out of a variable. And the cutting up in between only touches what is not in quotation marks.</p>
{play('lx-expand')}
<p>The animation shows the line after every step. Start with the example that is entered there and predict what it will look like next. Then change something small, put a pair of quotation marks round one of the words for instance, and watch in which step this word is now left in peace.</p>
{run('The order explains these results', """n=3
echo {1..$n}
seq -s ' ' 1 $n
echo ~ "~" ~root
pattern='*.txt'
echo $pattern
echo "$pattern"
empty=''
printf '[%s]' $empty x "$empty"; echo""", note='Braces run before variables, so {1..$n} saw the text $n and was left alone. seq does the counting instead. Quoted, ~ stays a plain tilde. The pattern stored in a variable is globbed only when unquoted. The unquoted empty variable vanished completely, the quoted one stayed as an empty argument.')}
<p>Four riddles, and each has its solution in the order.</p>
<p>The braces. <code>{{1..$n}}</code> gives the text <code>{{1..3}}</code> and not 1 2 3. When the braces were being dealt with, <code>$n</code> had not yet been filled in. The shell saw a range up to the letter sequence <code>$n</code>, could not do anything with it, and left it alone. Then n was filled in, too late. If you want to count up to a variable, take <code>seq</code> or the loop with <code>((</code>.</p>
<p>The tilde. <code>~</code> becomes the home folder, <code>"~"</code> remains a tilde. In scripts people like to write <code>"~/data"</code> and wonder why a folder called ~ comes into being. Take <code>"$HOME/data"</code>.</p>
<p>The star from the variable. <code>echo $pattern</code> shows three file names, although <code>*.txt</code> was in the variable as plain text. The filling in took place in step 3 and the stars only in step 5. So whatever comes out of the variable is searched for stars once more. With quotation marks it stays as it is.</p>
<p>The empty variable. In the last line three things were handed over, an empty one, an x and an empty one in quotation marks. Only two arrived. The first has disappeared without a trace. It was nothing, and nothing in the line leaves nothing behind. The third is an empty word, and that is something quite different from no word at all. It is the difference between an empty envelope and no envelope.</p>
{note('Globbing happens after variables are expanded, so a file name inside a variable can turn into a list of other files. That is why rm $f is dangerous and rm -- "$f" is safe.', 'warn')}
''', kw=['expansion order', 'brace expansion', 'tilde expansion', 'parameter expansion', 'command substitution', 'arithmetic expansion', 'word splitting', 'pathname expansion', 'globbing', 'quote removal', '{1..$n}'])

K.lesson('params', 'Parameter expansion: editing a value without sed', f'''
<h3>The pocket knife in the braces</h3>
<p>You have a path, <code>/home/learner/photos/trip.2026.jpg</code>, and you need only the name of the file. Or only the folder. Or the same thing with a different ending. You could call <code>sed</code>, or <code>cut</code>, or special commands such as <code>basename</code> and <code>dirname</code>. But the shell can do it itself. Between the braces after the dollar sign there is room not only for the name of the variable but also for what is to be done with it.</p>
{cmdtable([
    ('${#v}', 'Length of the value in characters', 'echo ${#name}'),
    ('${v:-word}', 'v, or word when v is unset or empty', 'port=${PORT:-8080}'),
    ('${v:=word}', 'Like :- and also assigns word to v', ': ${LOG:=/tmp/app.log}'),
    ('${v:?message}', 'Stop with an error when v is unset or empty', 'cd "${DIR:?DIR is not set}"'),
    ('${v:+word}', 'word only when v is set and not empty', 'echo ${debug:+-v}'),
    ('${v#pat} ${v##pat}', 'Remove the shortest or longest match from the start', 'echo ${path##*/}'),
    ('${v%pat} ${v%%pat}', 'Remove the shortest or longest match from the end', 'echo ${file%.*}'),
    ('${v/old/new} ${v//old/new}', 'Replace the first match, or every match', 'echo ${s// /_}'),
    ('${v:start:len}', 'A slice, counting from 0. A negative start counts from the end', 'echo ${d:0:4}'),
    ('${v^^} ${v,,} ${v^}', 'Upper case, lower case, capital first letter', 'echo ${name^^}')])}
<p>At first this looks like somebody has sneezed on the keyboard. So let us give the signs a memory aid. On an American keyboard the <code>#</code> is to the left of the <code>$</code> and the <code>%</code> is to the right of it. <code>#</code> cuts off something at the left, that is, at the beginning. <code>%</code> cuts off something at the right, at the end. One sign cuts off as little as possible, two as much as possible.</p>
{run('Taking a path apart', """path=/home/learner/photos/trip.2026.jpg
echo "${#path} characters"
echo "file name: ${path##*/}"
echo "folder:    ${path%/*}"
echo "no ext:    ${path%.*}"
echo "short cut: ${path%%.*}"
echo "extension: ${path##*.}"
name=asha
echo "${name^} ${name^^} ${name:0:3}"
title="report for the year"
echo "${title// /_}"
echo "port ${PORT:-8080}, debug flag [${DEBUG:+-v}]"
for f in notes.txt poem.txt; do echo mv "$f" "${f%.txt}.md"; done""", note='One # or % removes the shortest match, two remove the longest. ${path%%.*} stopped at the first dot. PORT and DEBUG are not set, so :- gave the default and :+ gave nothing. The loop only prints the mv commands, a safe way to preview a bulk rename.')}
<p>Work through the first four with a pencil. <code>${{path##*/}}</code> means: at the left, as much as possible, everything up to and including a slash. What remains is the name of the file. <code>${{path%/*}}</code> means: at the right, as little as possible, a slash and everything after it. What remains is the folder. These two you will use most often.</p>
<p>Then the ending. The file is called <code>trip.2026.jpg</code> and has two dots. <code>${{path%.*}}</code> cuts off the shortest piece, <code>.jpg</code>. <code>${{path%%.*}}</code> cuts off the longest, <code>.2026.jpg</code>. Which one is right depends on what you meant. With <code>archive.tar.gz</code> you want the longest, with <code>trip.2026.jpg</code> you want the shortest. The computer cannot know that. But you can.</p>
<p>The last line of the box shows a habit from which everybody can learn. It is supposed to rename a series of files. But there is an <code>echo</code> in front of the <code>mv</code>. So nothing is renamed. It only shows what would happen. You look at the list, and only if it is right do you delete the word echo. Always do it like this when a command concerns many files. It is the dress rehearsal before the performance.</p>
<h3>Defaults and seat belts</h3>
<p>Two forms are particularly valuable in scripts. <code>${{PORT:-8080}}</code> takes a default if nothing has been said. And <code>${{DIR:?DIR is not set}}</code> stops the script with this message if it is empty.</p>
<p>The second is a seat belt, and there is a story behind it that has happened in similar form many times. In a script there stands <code>rm -rf "$DIR/"*</code>. One day DIR is empty, because of a typing error further up. Then this reads <code>rm -rf /*</code>. With <code>"${{DIR:?}}/"*</code> the script would have stopped with an error message instead. Three characters. Wherever you delete something on the strength of a variable, put them in.</p>
{lab('Cut and change values', [
    ('Set the variable <code>file</code> to <code>report.final.txt</code>.', 'file=report.final.txt', [{'env': ['file', 'report.final.txt']}]),
    ('Print the value of file without its last extension.', 'echo ${file%.*}', [{'cmd': r'%'}, {'out': '^report.final$'}]),
    ('Print only the extension of file.', 'echo ${file##*.}', [{'cmd': r'##'}, {'out': '^txt$'}]),
    ('Print the length of the value of file.', 'echo ${#file}', [{'cmd': r'\$\{#file\}'}, {'out': '^16$'}]),
    ('Print the value of file in capital letters.', 'echo ${file^^}', [{'cmd': r'\^\^'}, {'out': '^REPORT.FINAL.TXT$'}]),
    ('The variable town is not set. Print its value with Pune as the default.', 'echo ${town:-Pune}', [{'cmd': r':-'}, {'out': '^Pune$'}]),
    ('Print the value of file with every dot replaced by an underscore.', 'echo ${file//./_}', [{'cmd': r'//'}, {'out': '^report_final_txt$'}])])}
<h3>A second example: the sheet music of the brass band</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The brass band of a village near Brixen has scanned its sheet music, 1,340 files. The names come from three different people: <code>Radetzky Marsch - Tuba.PDF</code>, <code>radetzky_marsch-trompete1.pdf</code>, <code>Radetzky Marsch Klarinette.pdf</code>. Nobody can find anything any more.</p>
<p>Moritz, who plays the horn, agrees with the others on a scheme: small letters, underscores instead of spaces, the ending <code>.pdf</code>. He writes a loop over all files, and in it three lines. First <code>new="${{f,,}}"</code>, everything in small letters. Then <code>new="${{new// /_}}"</code>, spaces become underscores. Then he takes out the doubled ones. And at the end <code>echo mv -n -- "$f" "$new"</code>.</p>
<p>He runs it and pipes the result to <code>less</code>. At the sixth screen he stops. Two different files would get the same name, a <code>Tuba.PDF</code> and a <code>tuba.pdf</code>, and they are not the same piece. Without the echo one would have overwritten the other. The <code>-n</code>, by the way, would have prevented this too, since it means &ldquo;never overwrite&rdquo;. He had fastened both belts.</p>
<p>He sorts out the 17 cases by hand, deletes the word echo, and runs it. It takes three seconds. At the next rehearsal somebody asks how many evenings it took him. He tells the truth, one, and that he spent it reading and not typing.</p>
''', kw=['parameter expansion', '${#var}', '${var:-default}', '${var:=}', '${var:?}', '${var:+}', '${var#}', '${var##}', '${var%}', '${var%%}', '${var/old/new}', 'substring', '${var^^}', 'basename', 'dirname', 'file extension'])

K.lesson('subst', 'Command, arithmetic and process substitution, and IFS', f'''
<h3>Let somebody else fill in the gap</h3>
<p>In a sentence such as &ldquo;Today is the ____&rdquo; you can write the date yourself. Or you say to somebody: &ldquo;Look at the calendar and write in there what you see.&rdquo; The second is better if the note is still to be right tomorrow.</p>
<p><code>$(command)</code> does exactly that. The shell runs the command and puts its output at this place. The formal name is command substitution.</p>
{cmdtable([
    ('$(command)', 'The output of the command, with trailing newlines removed', 'today=$(date +%F)'),
    ('`command`', 'The old form of $( ). It is hard to nest, so prefer $( )', 'echo `whoami`'),
    ('$((expression))', 'Whole number arithmetic: + - * / % **', 'echo $((7 / 2))'),
    ('<(command)', 'Process substitution: the output as a file name to read', 'diff <(sort a) <(sort b)'),
    ('IFS=: read -r a b', 'Split one line at colons into variables', 'IFS=: read -r user pw uid <<< "$line"')])}
{run('Substitutions, run for real', """echo "I am $(whoami) in $(pwd)"
count=$(ls | wc -l)
echo "$count entries here"
echo "outer $(echo "inner $(echo deepest)")"
echo $((7 / 2)) $((7 % 2)) $((2 ** 10)) $(( (3 + 4) * 2 ))
diff <(head -3 fruits.txt) <(sort fruits.txt | head -3)
echo <(true)
line="root:x:0:0:root:/root:/bin/bash"
IFS=: read -r user pw uid gid rest <<< "$line"
echo "$user has uid $uid and shell ${rest##*:}"
list="a,b,,c"
IFS=,
for x in $list; do echo "[$x]"; done
unset IFS
lines="$(printf 'x\\n\\n\\n')"
echo "[$lines]\"""", note='$( ) nests without escaping. Arithmetic is whole numbers only, so 7 / 2 is 3. diff read two command outputs as if they were files, and echo shows the name bash gave such a file. With IFS set to a comma, splitting kept the empty field between the two commas. Command substitution removed all three trailing newlines.')}
<p><code>count=$(ls | wc -l)</code> is the pattern that you will see in every script: do something, and keep the result under a name.</p>
<p><code>$((...))</code> with two pairs of brackets calculates. It knows only whole numbers. 7 / 2 is 3 there, and the rest is dropped without comment. For amounts of money this is dangerous. Either you calculate in cents, or you take awk.</p>
<p><code>&lt;(command)</code> looks odd and is a small treasure. Some programs, such as <code>diff</code>, want two files. But what you have is two commands whose results you would like to compare. With <code>&lt;( )</code> the shell pretends that the output is a file. In the box you even see the name that it gives it, <code>/dev/fd/63</code>. In this way you compare, for instance, the packages installed on two servers in a single line, without having to clear up two auxiliary files afterwards.</p>
<h3>Where the shell cuts</h3>
<p>When the shell cuts up a line, it does so at spaces, tab characters and line breaks. This list is in a variable of its own called <code>IFS</code>. If you put another character in it, it cuts there.</p>
<p>The example with the line from the password file shows the clean way of doing this: <code>IFS=: read -r user pw uid gid rest</code>. If the setting stands directly in front of the command, it applies to this one command only. Afterwards everything is as before. If you set IFS on a line of its own, as in the second example, it applies from then on to everything, until you put it back. Somebody forgets that, and thirty lines further down a completely innocent command begins to behave strangely.</p>
<p>Notice too that with <code>a,b,,c</code> the empty field in the middle has been preserved. With spaces this would not have happened, there many count as one. This distinction is intended. Spaces are used for padding. Commas mean something.</p>
<p>The last line of the box shows one more thing that can surprise you: <code>$( )</code> cuts off all the line breaks at the end. In nearly every case that is what you want, because every command puts one at the end. Very rarely it is not, and then you should at least know about it.</p>
{note('$((...)) has no fractions. For decimals use awk, for example awk "BEGIN { print 7 / 2 }", or bc.', 'tip')}
''', kw=['command substitution', '$(...)', 'backticks', 'arithmetic expansion', '$((...))', 'integer arithmetic', 'process substitution', '<(...)', 'IFS', 'field separator', 'read with IFS', 'word splitting'])

K.lesson('levels', 'Expansions from school to research', f'''
<h3>Why the rules are as they are</h3>
<p>You may ask yourself who thinks up something so confusing. The answer is: nobody. The shell was made in the seventies for people who sat at a slow machine and wanted to type as little as possible. For them it was a blessing that <code>ls $files</code> turned a variable with three names into three arguments. In those days file names had no spaces. Nobody would have had the idea.</p>
<p>Then came file names with spaces, scripts of a thousand lines, and people from all over the world who had never met the inventors. But by this time there were millions of scripts that relied on the old rules. So they remained. When you put quotation marks around a variable, you are making good something that was practical fifty years ago.</p>
{ladder(
    '<p>Before a command runs, bash replaces parts of the line: braces, ~, $variables, $(commands) and wildcards. Quotes decide what may be replaced. Double quotes around variables keep values with spaces in one piece.</p>',
    '<p>The order is fixed: brace, tilde, then parameter, arithmetic and command substitution from left to right, then word splitting with IFS, pathname expansion and quote removal. Only results that were not in double quotes are split and globbed, which is why "$var" is safe and $var is not.</p>',
    '<p>Word splitting treats IFS white space and other IFS characters differently: runs of white space count as one separator and are trimmed at the ends, while each other character such as a colon ends a field, so a::b gives an empty field. Command substitution runs in a subshell, so variables set inside it are lost. set -f turns pathname expansion off, and shopt -s nullglob makes a pattern with no match disappear instead of staying as text.</p>',
    '<p>The POSIX standard defines these steps in its Shell Command Language chapter, and the Smoosh project (Greenberg and Blatt, POPL 2020) turned them into an executable formal model that was tested against real shells. It found places where shells disagree with the standard and with each other. Static analysers such as ShellCheck flag unquoted expansions (warning SC2086) because word splitting and globbing of data is a frequent source of bugs and security holes.</p>')}
{scene('the file with a space', '<p>A nightly cleanup script ran <code>rm $old</code> on a file called <code>backup 2026.tar</code>. Word splitting turned it into two arguments, backup and 2026.tar, and the script deleted an unrelated file called backup. The fix was one pair of quotes: <code>rm -- "$old"</code>. The team added ShellCheck to their CI so the same mistake is caught before a merge.</p>')}
<p>ShellCheck, which is mentioned in this story, is a free program that reads your script and points out such places. &ldquo;Double quote to prevent globbing and word splitting&rdquo; is its most frequent sentence. Install it with <code>sudo apt install shellcheck</code> and let it read everything that you write. It is as if an experienced colleague were looking over your shoulder without ever getting impatient. Every one of its messages has a number and a page with an explanation, and by reading these pages you will learn more about the shell than from most books.</p>
<h3>A wrong belief: it works with my files, so it is right</h3>
<p>A script without quotation marks works with all files whose names have no spaces. So it works in your test, on your computer, and for months. Then somebody uploads a file called <code>Invoice March.pdf</code>. The script was wrong from the first day. It only did not show it. So always test with at least one file with a space in its name, one whose name begins with a dash, and an empty one. If it survives these three, it will survive a great deal.</p>
<h3>What you should take with you</h3>
<ul><li>Double quotes keep together and fill in dollar signs. Single quotes keep together and change nothing.</li><li>Put double quotes around every <code>"$variable"</code>, unless you know exactly why not.</li><li>The order is: braces, dollar signs, cutting up, stars. This explains most puzzles.</li><li><code>${{f##*/}}</code> is the name, <code>${{f%/*}}</code> the folder, <code>${{f%.*}}</code> without the ending, <code>${{x:-default}}</code> with a default.</li><li><code>$( )</code> puts in an output, <code>$(( ))</code> calculates with whole numbers, <code>&lt;( )</code> turns an output into a file.</li><li>With many files an <code>echo</code> first, as a dress rehearsal.</li></ul>
<p>Something for today: make a folder with three files, <code>a b.txt</code>, <code>-x.txt</code> and <code>c.txt</code>. For the second you need <code>touch ./-x.txt</code>. Now write a loop that shows the name without the ending for each of them. Then leave out the quotation marks on purpose and watch what breaks. You will remember that better than any rule.</p>
''', kw=['POSIX shell expansion', 'IFS white space', 'empty field', 'subshell', 'set -f', 'nullglob', 'Smoosh', 'ShellCheck SC2086', 'rm with spaces'])

K.quiz('e', 'What does echo \'$HOME\' print?', ['/home/learner', '$HOME', 'HOME', 'nothing'], 1, 'Single quotes.', 'Nothing is expanded inside single quotes.')
K.quiz('e', 'What does echo "$HOME" print?', ['/home/learner', '$HOME', '"$HOME"', 'HOME'], 0, 'Double quotes.', 'Variables are expanded inside double quotes.')
K.quiz('e', 'Which quoting keeps a file name with a space as one argument and still expands the variable?', ['None', '"$file"', "'$file'", '$file'], 1, 'Quote variables.', 'Double quotes keep spaces and expand $file.')
K.quiz('e', 'What does $(whoami) do inside a command?', ['Prints the word whoami', 'Puts the output of whoami into the line', 'Runs whoami in the background', 'Nothing'], 1, 'Command substitution.', 'The output replaces the $( ).')
K.quiz('m', 'n=3. What does echo {1..$n} print?', ['1 2 3', '{1..3}', '1..3', 'an error'], 1, 'Braces come first.', 'Brace expansion runs before $n is expanded, so the braces are left alone.')
K.quiz('m', 'path=/a/b/c.tar.gz. What is ${path##*/}?', ['/a/b', 'c.tar.gz', 'c', 'gz'], 1, 'Longest from the start.', '##*/ removes everything up to the last slash.')
K.quiz('m', 'file=c.tar.gz. What is ${file%.*}?', ['c', 'c.tar', 'gz', 'tar.gz'], 1, 'Shortest from the end.', '% removes the shortest match, .gz.')
K.quiz('m', 'What does echo $((7 / 2)) print?', ['3.5', '3', '4', 'an error'], 1, 'Whole numbers.', 'Shell arithmetic drops the fraction.')
K.quiz('m', 'Which operator stops a script with a message when a variable is empty?', ['${v:-msg}', '${v:+msg}', '${v:?msg}', '${v:=msg}'], 2, 'Question mark.', ':? prints the message and stops.')
K.quiz('h', 'Which step happens last of these?', ['Word splitting', 'Pathname expansion', 'Brace expansion', 'Parameter expansion'], 1, 'Wildcards late.', 'Pathname expansion comes after word splitting.')
K.quiz('h', 'IFS=: and line="a::b". How many words does $line give when unquoted?', ['2', '3', '1', '4'], 1, 'Each colon ends a field.', 'a, an empty field and b.')
K.quiz('h', 'What does diff <(sort a) <(sort b) give diff as arguments?', ['The sorted text', 'Two file names such as /dev/fd/63 and /dev/fd/62', 'The words sort a and sort b', 'Nothing'], 1, 'Process substitution.', 'Each <( ) becomes a file name to read from.')
K.quiz('x', 'Why is count set inside $(count=5) lost afterwards?', ['It is a syntax error', 'Command substitution runs in a subshell', 'count is read only', 'It is not lost'], 1, 'Child process.', 'Changes inside a subshell do not reach the parent.')

K.calc('e', 'name=Asha. What is ${#name}?', '4', 'Count the characters.', ['A, s, h, a.', 'Four characters.', eq('4')], check=4)
K.calc('e', 'What does $((2 ** 10)) give?', '1024', 'Power.', ['** is a power.', '2 to the power 10.', eq('2^10 = 1024')], check=1024)
K.calc('m', 'What does $(( (3 + 4) * 2 - 5 % 3 )) give?', '12', 'Brackets, then *, then %, then −.', ['3 + 4 = 7.', '7 × 2 = 14 and 5 % 3 = 2.', eq('14 − 2 = 12')], check=12)
K.calc('m', 'd=2026-11-23. Using ${d:5:2}, which number is the month?', '11', 'Start at 5, take 2.', ['Characters 0 to 3 are 2026, 4 is a dash.', 'Characters 5 and 6 are 11.', eq('11')], check=11)
K.calc('m', 'echo {a,b}{1,2,3} prints how many words?', '6', 'Every pair.', ['2 choices in the first braces.', '3 choices in the second.', eq('2 × 3 = 6')], check=6)
K.calc('h', 'IFS=, and list="x,,y,". How many fields does unquoted $list give?', '3', 'A final comma adds no empty field.', ['x, then an empty field between the two commas.', 'Then y. The last comma only ends y.', eq('3 fields')], check=3)

K.must('Quoting', 'Single quotes keep everything literal, double quotes keep spaces and wildcards but expand $ and $( ), a backslash protects one character, $\'...\' understands codes like a tab.')
K.must('Order', 'Brace, tilde, then parameter, arithmetic and command substitution, then word splitting, pathname expansion and quote removal.')
K.must('Quote variables', 'Write "$var" and "$(cmd)". Unquoted results are split at IFS and globbed, so spaces and * in data break the command.')
K.must('Parameter expansion', '${#v} length, ${v:-d} default, ${v:?msg} required, ${v#p} ${v##p} cut from the start, ${v%p} ${v%%p} cut from the end, ${v//a/b} replace, ${v:s:n} slice, ${v^^} ${v,,} case.')
K.must('Substitution', '$(cmd) output (trailing newlines removed), $((expr)) whole number maths, <(cmd) output as a file name, IFS sets where splitting and read cut.')

T = K.topic(
    slug='expansions', topic='expansions',
    step=(1, 'Writing scripts', 'lx-script-1', 'Turn commands into reusable scripts: the shebang, arguments, exit statuses, input and output, and how the shell expands every word.', 'Intermediate'),
    title='Quoting and expansions', short='Expansions', badge='1.2', minutes=50, added='2026-11-23',
    lead='See exactly what bash does to a command line before it runs: four kinds of quoting, the fixed order of expansions, parameter expansion to cut and change values, command, arithmetic and process substitution, and IFS.',
    desc='Backslash, single, double and ANSI-C quoting, the order of expansions from the bash manual, brace and tilde expansion, word splitting with IFS, pathname expansion, quote removal, parameter expansion operators for defaults, prefixes, suffixes, replacement, slices and case, command substitution, arithmetic expansion and process substitution.',
    summary='Quoting, the order of expansions, ${...} operators, $( ), $(( )), <( ) and IFS.',
    keywords=['quoting', 'expansion', 'parameter expansion', 'word splitting', 'IFS', 'command substitution', 'arithmetic expansion', 'process substitution', 'brace expansion', 'globbing'],
    recap='<p>Bash expands a line in a fixed order: braces, tilde, variables and substitutions, word splitting, wildcards and quote removal. Double quotes stop splitting and globbing, and ${...} edits values without extra programs.</p>')
