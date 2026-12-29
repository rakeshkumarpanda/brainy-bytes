# Shell scripting 2.2: loops. for over words, globs, braces and "$@", the C-style for (( )), while and until,
# reading a file line by line with while IFS= read -r, IFS for fields, reading command output with < <( ), the pipe
# subshell trap, break and continue with levels, redirecting a whole loop, nullglob, find -print0 with read -d '',
# select menus. Sources: bash(1) sections Compound Commands (for, while, until, select), SHELL BUILTIN COMMANDS
# (read, break, continue, shopt), Pipelines (each command in a pipeline runs in a subshell), the GNU Bash Reference
# Manual 3.2.5.1 and 4.3.2.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq, flow
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('for', 'for loops: one pass per item', f'''
<h3>A stack of envelopes</h3>
<p>In front of you lie sixty invitations, and next to them sixty envelopes. You take the first card, put it in, stick it down, put on a stamp, lay it on the pile. Then the second. After the fourth you no longer think about it. The hands do always the same thing, only the card is a different one each time.</p>
<p>A loop is this work for the computer. You describe once what is to be done with one card, and you say which cards there are. The rest happens by itself, with six, with sixty or with sixty thousand.</p>
{shape('Two kinds of for loop', """for NAME in WORD1 WORD2 ...; do
  ...                  # $NAME is each word in turn
done

for (( INIT; TEST; STEP )); do
  ...                  # runs while TEST is not 0
done""")}
<p><code>for</code> is the loop for a list. &ldquo;For every card in this pile, do the following.&rdquo; The name after for is the hand: in each pass a different card is in it. Between <code>do</code> and <code>done</code> stands what happens to it.</p>
{table(['List', 'Gives', 'Example'], [
    ['plain words', 'exactly those words', '<code>for c in red green blue</code>'],
    ['a glob', 'the matching file names, sorted', '<code>for f in *.csv</code>'],
    ['braces', 'a range or a set', '<code>for n in {1..10}</code>'],
    ['<code>"$@"</code>', 'every argument of the script', '<code>for arg in "$@"</code> (or just <code>for arg</code>)'],
    ['<code>$(command)</code>', 'the output, split into words', '<code>for u in $(cut -d: -f1 /etc/passwd)</code>']])}
<p>The list can come from anywhere. You can write it out. You can let the shell find it, with a star. You can count it off with braces. Or it is the list of words that somebody has written after your script, <code>"$@"</code>.</p>
{play('lx-loop')}
<p>Look in the animation at what happens first: the whole list is put together before the first pass begins. This has a consequence. If a new file appears in the folder while the loop is running, it does not get a turn. The pile was already lying on the table.</p>
<p>A loop drawn as a road is a circle with a way out. In the three pictures below you see a loop that counts, a loop that goes through a list, and one loop inside another. In the third count how often the inner circle is run through before the outer one moves on by a single step. With three rows and four columns that is twelve times, and it is the reason why nested loops become slow so quickly.</p>
{flow('bash', 'cf-for', 'cf-foreach', 'cf-nested-loops')}
{run('for loops, run for real', """for city in Pune "New Delhi" Chennai; do
  echo "visiting $city"
done
for f in *.txt; do
  echo "$f has $(wc -l < "$f") lines"
done
for n in {1..5}; do printf '%d ' $((n * n)); done; echo
for (( i = 10; i > 0; i -= 4 )); do echo "countdown $i"; done
for f in *.xyz; do echo "found [$f]"; done
shopt -s nullglob
for f in *.xyz; do echo "found [$f]"; done
echo "after the loop f is still [$f]\"""", note='The quotes kept New Delhi as one item. *.txt was sorted alphabetically. With no matching file, *.xyz stayed as literal text and the loop ran once with it. After shopt -s nullglob the pattern vanished and the loop did not run at all. The loop variable keeps the last value it had.')}
<p>Let us go through the pieces. &ldquo;New Delhi&rdquo; stayed together because of the quotation marks. With <code>*.txt</code> the shell has already sorted the names. With <code>{{1..5}}</code> it counts.</p>
<p>The fourth has three parts between double brackets, <code>i = 10</code>, <code>i &gt; 0</code>, <code>i -= 4</code>. Begin at ten. Go on as long as it is greater than zero. After every pass take four away. This form comes from the language C, and you take it whenever counting is about more than one, two, three.</p>
<p>Then the strange case. There is no file with the ending <code>.xyz</code>, and yet the loop runs once, with the text <code>*.xyz</code> in its hand. If a pattern finds nothing, bash leaves it as it is. If your loop deletes or uploads something, it now tries that with a file that is called &ldquo;star dot xyz&rdquo;. With <code>shopt -s nullglob</code> you say: if nothing fits, then the list is empty. Then it does not run at all, and that is what you meant.</p>
{note('Do not loop over $(ls) or $(cat file). File names with spaces are split into pieces. Use a glob for files and while read for lines.', 'warn')}
<p>This warning is about one of the most widespread bad habits. <code>for f in $(ls)</code> works, until a file with a space in its name comes along. First ls writes the names as text. Then the shell cuts the text up at the spaces. From <code>My photo.jpg</code> come <code>My</code> and <code>photo.jpg</code>. With <code>for f in *</code> nothing is ever written out and cut up again. The shell hands on the names in one piece. So the better solution is also the shorter one.</p>
''', kw=['for loop', 'for in', 'do done', 'C-style for', 'for (( ))', 'loop over files', 'glob in for', 'brace range', 'nullglob', 'for arg in "$@"'])

K.lesson('while', 'while and until, and reading files line by line', f'''
<h3>Stir until it thickens</h3>
<p>A recipe says: &ldquo;Stir until the sauce thickens.&rdquo; It does not say &ldquo;stir 47 times&rdquo;. Nobody knows beforehand how many times it will be. So you stir, look, stir, look. When it is thick, you stop.</p>
<p>For a pile of cards you take <code>for</code>. For stirring you take <code>while</code>: as long as something is true, go on. Its counterpart is <code>until</code>: go on until something is true. The two are mirror images, and you choose the one that sounds more natural when you say the sentence aloud.</p>
{cmdtable([
    ('while CMD; do ...; done', 'Repeat while CMD exits with 0', 'while (( n < 5 )); do ...; done'),
    ('until CMD; do ...; done', 'Repeat until CMD exits with 0', 'until ping -c1 host; do sleep 5; done'),
    ('while true; do ...; done', 'Repeat for ever, leave with break', 'while true; do read -r cmd || break; done'),
    ('while IFS= read -r line; do ...; done < file', 'One pass per line, the line kept exactly', 'while IFS= read -r line; do echo "$line"; done < notes.txt'),
    ('while IFS=, read -r a b c; do ...; done < file.csv', 'Split each line into fields', 'while IFS=, read -r name subj score; do ...; done < marks.csv'),
    ('while read -r x; do ...; done < <(cmd)', 'Read the output of a command, in the current shell', 'while read -r pid; do ...; done < <(pgrep bash)')])}
<p>Here too it helps to see the road. In the first picture the question stands before the work, so it may happen that nothing is done at all. In the second the work comes first and the question afterwards, so it is done at least once. That is like tasting the soup: you have to have tasted it once before you can say whether it needs salt. bash has no word of its own for this second form. You build it with <code>while true</code> and a <code>break</code> at the end. And the third shows what happens when the way out is missing.</p>
{flow('bash', 'cf-while', 'cf-dowhile', 'cf-infinite')}
{run('while, until and reading lines', """n=1
while (( n <= 3 )); do echo "round $n"; (( n++ )); done
until [ -e ready.flag ]; do echo "not ready, creating the flag"; touch ready.flag; done
while IFS= read -r line; do
  echo "line: [$line]"
done < poem.txt
total=0
while IFS=, read -r name subject score; do
  [ "$name" = name ] && continue
  total=$(( total + score ))
done < marks.csv
echo "total of all scores: $total"
count=0
grep a fruits.txt | while read -r f; do (( count++ )); done
echo "after the pipe: count=$count"
count=0
while read -r f; do (( count++ )); done < <(grep a fruits.txt)
echo "with < <( ): count=$count\"""", note='IFS= keeps leading spaces and -r keeps backslashes, so each line arrives exactly as written. The header line of marks.csv was skipped with continue. After the pipe the count was still 0, because every part of a pipeline runs in its own subshell and its variables are lost. Process substitution kept the loop in the current shell.')}
<p>The <code>until</code> example is a pattern that you will need: wait until a file appears. Or until a server answers. Put a <code>sleep 2</code> in it, though, otherwise the computer asks ten thousand times a second, like a child in the back of the car. And put an upper limit in it too. &ldquo;Until the server answers&rdquo; goes on for ever if the server is never switched on again.</p>
<p>Then comes the most important pattern in this chapter: reading a file line by line.</p>
<p><code>while IFS= read -r line; do ... done &lt; file</code></p>
<p>Every piece in it has a reason. <code>read</code> takes one line and reports success as long as there was one. At the end of the file it reports failure, and that ends the loop. <code>-r</code> leaves backslashes in peace. <code>IFS=</code> keeps spaces at the start. And the <code>&lt; file</code> stands right at the end, behind done. It belongs to the whole loop. The file is opened once, and with each pass one line further is read from it. If it were inside, the first line would be read again and again.</p>
<p>In the second example, IFS is a comma and three names are given. So the line is distributed among three variables. That is how you work through a small table.</p>
<h3>The counter that would not count</h3>
<p>Now to the riddle at the end of the box. <code>count=0</code>, then a pipe into a loop that counts up, and afterwards the count is still 0. It has counted. You can put an echo into it and watch. But afterwards nothing of it is left.</p>
<p>The explanation is in the chapter on pipes. Each part of a pipeline is a process of its own. The loop behind the <code>|</code> runs in a child. The child has a copy of the count, counts that up to 6, and then ends. Its copy goes with it. The mother has never heard anything about it.</p>
<p>The solution turns the direction round. With <code>done &lt; &lt;(grep a fruits.txt)</code> it is the grep that is the child, and the loop stays at home. Now the 6 is there. If one day a variable is mysteriously empty after a loop, look first for a pipe in front of it.</p>
<h3>Reading from two places at once</h3>
<p>A small trap appears as soon as a command inside the loop also wants to read something. <code>ssh</code> is the best known example. You have a list of servers, and with each of them you want to run something. The loop runs once and then stops, although there are twelve servers in the list. ssh reads from its input too, and its input is the same file as that of the loop. It has swallowed the other eleven lines, like a dog that sits under the table on which you are laying out the biscuits.</p>
<p>The remedy is to give this command an empty plate of its own: <code>ssh -n "$server" uptime</code>, or in general <code>&lt; /dev/null</code> behind the command inside. If a loop stops after the first pass for no reason that you can see, think of the dog.</p>
{note('The last line of a file without a final newline is still read into the variable, but read returns 1, so the loop skips it. Write while IFS= read -r line || [ -n "$line" ] to keep it.', 'tip')}
''', kw=['while loop', 'until loop', 'while true', 'while read', 'read line by line', 'IFS= read -r', 'CSV fields', 'process substitution', 'pipe subshell', 'last line without newline'])

K.lesson('control', 'break, continue and whole-loop redirection', f'''
<h3>&ldquo;Not this one&rdquo; and &ldquo;that is enough&rdquo;</h3>
<p>You are looking through a box with old photographs. With some of them you say: not this one, on to the next. And when you have found the one that you were looking for, you say: that is enough, and put the lid on.</p>
<p>The first is <code>continue</code>. The rest of this pass is skipped, and the next one begins. The second is <code>break</code>. The loop is over.</p>
{table(['Command', 'Effect'], [
    ['<code>break</code>', 'leave the loop now, continue after done'],
    ['<code>continue</code>', 'skip the rest of this pass, start the next one'],
    ['<code>break 2</code>, <code>continue 2</code>', 'act on the loop 2 levels out (for nested loops)'],
    ['<code>done > file</code>', 'send the output of every pass into one file, opened once'],
    ['<code>done | sort</code>', 'pipe the whole loop output into another command'],
    ['<code>select x in a b c</code>', 'print a numbered menu and read a choice into x, until break']])}
<p>In the two pictures you can see the difference better than in any description. With break the road leads out of the circle. With continue it leads back to the start of the circle.</p>
{flow('bash', 'cf-break', 'cf-continue')}
{run('Controlling loops', """for n in {1..10}; do
  (( n % 2 )) && continue
  (( n > 8 )) && break
  echo "even $n"
done
for row in A B C; do
  for col in 1 2 3; do
    [ "$col" = 3 ] && continue 2
    [ "$row" = C ] && break 2
    printf '%s%s ' "$row" "$col"
  done
done; echo
for f in *.txt; do echo "$(wc -l < "$f") $f"; done | sort -n
for i in 1 2 3; do echo "entry $i"; done > entries.log
cat entries.log
find . -maxdepth 1 -name '*.txt' -print0 | sort -z | while IFS= read -r -d '' f; do echo "safe: [$f]"; done""", note='continue skipped odd numbers and break stopped at 10. continue 2 jumped to the next row before column 3, and break 2 left both loops when row C began. The whole loop output was sorted or written to a file at once. With -print0 and read -d an empty delimiter, every name arrives whole, even one with spaces or a newline.')}
<p>In the first example the odd numbers are skipped, and at more than 8 it is over. <code>(( n % 2 )) &amp;&amp; continue</code> reads like this: if there is a remainder when dividing by two, on to the next one.</p>
<p>It is a good habit to put such lines right at the top of the loop. &ldquo;If it is not a photo, on. If there is already a small version of it, on. If it is empty, on.&rdquo; After that comes the actual work, and it does not have to be indented five times. It is the same idea as with the conditions: first show the unsuitable ones to the door.</p>
<p>With <code>break 2</code> and <code>continue 2</code> you leave two loops, one inside the other, in a single step. If you use this more than once a year, the script probably wants to be divided up.</p>
<p>The last three examples show something that many people overlook. The entire loop is like one single command. You can put an arrow behind <code>done</code>, and everything that is output in all the passes goes into one file. You can put a pipe behind it and sort the whole thing. The file is then opened only once and not again for each pass. And you do not have to write <code>&gt;&gt;</code> into every line.</p>
<p>The very last one is the bomb proof version for strange file names: <code>find</code> with <code>-print0</code>, and read with <code>-d ''</code>. Copy it when you need it. Nobody types it from memory.</p>
{sample('A select menu (interactive)', """PS3="Pick a size: "
select size in small medium large quit; do
  [ "$size" = quit ] && break
  echo "you chose $size"
done""", out="""1) small
2) medium
3) large
4) quit
Pick a size: 2
you chose medium
Pick a size: 4""", note='select prints the menu to stderr, shows PS3 as the prompt and reads a number. An invalid number leaves the variable empty.')}
<p><code>select</code> is a small gift for scripts that a person operates. It builds a menu with numbers, asks, and does it again until you say break. It is not beautiful. It takes five lines.</p>
{lab('Loop like a pro', [
    ('Print the numbers 1 to 5, each on its own line, with a for loop and a brace range.', 'for n in {1..5}; do echo $n; done', [{'cmd': r'^\s*for\b.*\{1\.\.5\}'}, {'out': '^1$'}, {'out': '^5$'}]),
    ('With a C-style for loop, print 0 2 4 6 8 on separate lines.', 'for ((i=0; i<10; i+=2)); do echo $i; done', [{'cmd': r'for\s*\(\('}, {'out': '^8$'}]),
    ('Loop over every .txt file and print its name followed by the word file, like notes.txt file.', 'for f in *.txt; do echo "$f file"; done', [{'cmd': r'for\s+\w+\s+in\s+\*\.txt'}, {'out': r'^notes\.txt file$'}]),
    ('Read poem.txt line by line with while read and print each line in capital letters using ${line^^}.', 'while IFS= read -r line; do echo "${line^^}"; done < poem.txt', [{'cmd': r'while.*read'}, {'out': '^TWINKLE TWINKLE LITTLE STAR$'}]),
    ('Use while read with IFS=, on marks.csv to print the first field of every line.', 'while IFS=, read -r name rest; do echo "$name"; done < marks.csv', [{'cmd': r'IFS=,'}, {'out': '^Meera$'}]),
    ('Set n to 1, then use until to double n until it is at least 100, and print the final n.', 'n=1; until (( n >= 100 )); do (( n *= 2 )); done; echo $n', [{'cmd': r'\buntil\b'}, {'out': '^128$'}]),
    ('Print the numbers 1 to 10 but stop the loop with break when the number reaches 4, so only 1, 2 and 3 appear.', 'for n in {1..10}; do (( n == 4 )) && break; echo $n; done', [{'cmd': r'\bbreak\b'}, {'out': '^3$'}])])}
<h3>Showing how far it has got</h3>
<p>A loop that runs for an hour without saying anything makes people nervous. After ten minutes somebody presses Ctrl+C because they believe that it is hanging. So count along and say something from time to time.</p>
<p>You need three things for it. The number of all items, known beforehand, for example <code>files=(*.wav)</code> and then <code>${{#files[@]}}</code>, which you will get to know in the chapter on arrays. A counter that goes up by one with each pass. And a line such as <code>echo "$n of $total: $f" &gt;&amp;2</code>. It goes into the second chute, the one for messages. In this way you can still redirect the results into a file, and nevertheless you see on the screen where it is.</p>
<p>If there are thousands of passes, then say something only every hundredth time: <code>(( n % 100 == 0 )) &amp;&amp; echo "$n" &gt;&amp;2</code>. Whoever gets a sign of life waits more patiently. That applies to people on the telephone and to loops.</p>
<h3>A second example: 214 folders of field recordings</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small private sound archive in the hills north of Lake Balaton there are 214 folders, one for each village. In every one there are recordings as large WAV files. For the website they need small versions. Réka, who is on a placement there, is supposed to do it.</p>
<p>Her first loop converts everything, one after another. After forty minutes the train home is due, and she breaks it off. The next day it begins again at the first village. So she adds a line at the top: if there is already a small version, <code>continue</code>. Now she can interrupt it as often as she likes. It carries on where it had stopped. This ability is worth more than any speed. It even has a name, idempotent, and it means: doing it twice does no harm.</p>
<p>On the second day it stops at village 88, because one recording is damaged. The converter reports an error, and the script had been told to stop at errors. She thinks about it. For one broken file 126 villages should not have to wait. So she changes it: if the conversion fails, write the name in <code>failed.txt</code> and <code>continue</code>.</p>
<p>In the evening of the third day it is finished. In <code>failed.txt</code> there are 9 names. She listens to these nine herself. Seven can be saved with another program. In two there is nothing but noise, from 1962.</p>
<p>Take the three lines with you, since they belong in every loop that takes longer than a coffee break. Skip what is already done. Do not let one failure stop everything, but write it down. And look at the list at the end.</p>
''', kw=['break', 'continue', 'break 2', 'nested loops', 'done > file', 'loop output', 'select menu', 'PS3', 'find -print0', 'read -d', 'safe file names'])

K.lesson('levels', 'Loops from school to research', f'''
<h3>The price of a pass</h3>
<p>If a loop is slow, it is hardly ever because of the counting. It is because of what is started in it. Each call to <code>sed</code>, <code>cut</code> or <code>date</code> is a program of its own that has to be loaded, started and cleared away again. That takes about a thousandth of a second. With a hundred passes you do not notice it. With a million and three calls in each, it is most of an hour.</p>
<p>There are three ways out, in this order. First: see whether the shell can do it itself. <code>${{f%.*}}</code> instead of a call to sed costs practically nothing. Second: give the whole file to a tool that has the loop built in. <code>awk</code> goes through a million lines in one second, because it is started only once. Third: divide the work among several cores, with <code>xargs -P</code>. The third is the one that people think of first, and it should be the last.</p>
<p>A question to ask yourself is therefore: do I need a loop at all. <code>for f in *.txt; do wc -l "$f"; done</code> starts wc once for each file. <code>wc -l *.txt</code> starts it once. Many commands take a whole list of names. The best loop is often the one that the tool has already built in.</p>
{ladder(
    '<p>A loop repeats work. for goes through a list of items, while keeps going while something is true, and until keeps going until it becomes true. break stops a loop and continue skips to the next round.</p>',
    '<p>The for list is expanded once, before the first pass, so changing a variable inside the loop does not change the list. while runs its condition before every pass. Each part of a pipeline runs in a subshell, so variables set in cmd | while read are lost, while done < file and done < <(cmd) keep the loop in the current shell.</p>',
    '<p>Shell loops start a new process for every external command inside them, so a loop over a million lines that calls sed or cut each time is slow. Move the whole job into awk, or use parameter expansion and builtins inside the loop. read is slow too, since it reads one byte at a time from a pipe to avoid reading past the newline. mapfile -t arr < file reads all lines into an array in one step. shopt -s lastpipe (with job control off, as in scripts) runs the last part of a pipeline in the current shell.</p>',
    '<p>Studies of shell scripts in package repositories and CI pipelines find that loops over unquoted command output and word-split file names are common sources of bugs, which tools such as ShellCheck flag (SC2045 for looping over ls, SC2013 for reading lines with for). Research systems such as PaSh (EuroSys 2021) parallelise data-parallel shell pipelines automatically, and GNU parallel and xargs -P run loop bodies on many cores.</p>')}
{scene('the nightly image resize', '<p>A photo site resizes every new upload at night. The first script was <code>for f in $(ls uploads)</code> and failed on names with spaces. The fixed script uses <code>for f in uploads/*.jpg</code> with nullglob, skips files that already have a thumbnail with <code>[ -e "thumbs/${f##*/}" ] && continue</code>, and logs each pass with <code>done >> resize.log</code>. Later the team replaced the loop body with <code>find uploads -name "*.jpg" -print0 | xargs -0 -P 4</code> to use four cores.</p>')}
<h3>A wrong belief: an endless loop is always a mistake</h3>
<p><code>while true; do ... done</code> never ends by itself, and beginners are afraid of it. But a good part of the world consists of such loops. A web server is one: wait for a visitor, serve them, wait again. The shell in which you type is one too: read a line, carry it out, read the next. What matters is that something in it waits, a <code>sleep</code> or a <code>read</code>, and that there is a way out. An endless loop without waiting makes the fan of your computer howl. If that happens to you, Ctrl+C, and nothing bad has happened.</p>
<p>What really is a mistake is a loop whose end you believe in without having thought about it. <code>while [ "$n" -ne 10 ]; do (( n += 3 )); done</code>, starting with 0, goes 3, 6, 9, 12 and jumps over the ten. It never stops. So do not ask for &ldquo;equal&rdquo;, ask for &ldquo;less than&rdquo;. Then it stops in every case, even if it takes steps that you had not expected.</p>
<h3>What you should take with you</h3>
<ul><li><code>for</code> for a list, <code>while</code> for &ldquo;as long as&rdquo;, <code>until</code> for &ldquo;until&rdquo;.</li><li>For files <code>for f in *.txt</code>, never <code>for f in $(ls)</code>. With <code>nullglob</code> an empty result stays empty.</li><li>Lines are read with <code>while IFS= read -r line; do ... done &lt; file</code>.</li><li>A pipe into a loop makes it a child, and its variables are lost. <code>&lt; &lt;( )</code> avoids this.</li><li><code>continue</code> skips one, <code>break</code> ends everything. Put the skipping at the top.</li><li>Long loops should be able to start again without doing everything twice.</li></ul>
<p>Something for today: take a folder with at least ten files of yours and write a loop that prints name and size for each of them, sorted by size. The sorting belongs behind the <code>done</code>. Then add a line that skips everything smaller than a thousand bytes. <code>stat -c %s "$f"</code> tells you the size. And when it works, ask yourself whether <code>ls -lS</code> would not have done it as well. Sometimes it is good to have built the longer way once in order to appreciate the short one.</p>
''', kw=['loop performance', 'subshell in pipeline', 'lastpipe', 'mapfile', 'awk instead of loop', 'xargs -P', 'GNU parallel', 'PaSh', 'ShellCheck SC2045'])

K.quiz('e', 'Which word ends the body of a for loop?', ['end', 'fi', 'done', 'esac'], 2, 'do ... done.', 'Loops end with done.')
K.quiz('e', 'How many times does for x in a b c runs its body?', ['1', '2', '3', '4'], 2, 'One per word.', 'Three words, three passes.')
K.quiz('e', 'Which loop keeps going while its command fails?', ['while', 'until', 'for', 'select'], 1, 'The opposite of while.', 'until repeats while the condition fails.')
K.quiz('e', 'Which command skips the rest of the current pass?', ['break', 'continue', 'exit', 'return'], 1, 'Go to the next round.', 'continue starts the next pass.')
K.quiz('m', 'Which is the safe way to read a file line by line?', ['for line in $(cat f)', '<code>while IFS= read -r line; do ...; done &lt; f</code>', 'cat f | for line', 'read f'], 1, 'while read with IFS= and -r.', 'It keeps every line exactly.')
K.quiz('m', 'for f in *.pdf runs in a folder with no PDF files. What is $f in the single pass?', ['empty', '*.pdf', 'an error', 'the folder name'], 1, 'No match, no change.', 'An unmatched pattern stays as text unless nullglob is on.')
K.quiz('m', 'What does <code>for (( i = 0; i &lt; 3; i++ ))</code> print with echo $i in the body?', ['1 2 3', '0 1 2', '0 1 2 3', '3'], 1, 'Starts at 0, stops before 3.', '0, 1 and 2.')
K.quiz('m', 'Where do you put the input file for a while read loop?', ['After while', 'After read', 'After done, with <', 'Before for'], 2, 'Redirect the whole loop.', 'done < file feeds every read.')
K.quiz('m', 'Which ends both an inner and an outer loop at once?', ['break', 'break 2', 'continue 2', 'exit 2'], 1, 'Two levels.', 'break 2 leaves two loops.')
K.quiz('h', '<code>count=0; cmd | while read -r x; do (( count++ )); done; echo $count</code> prints 0. Why?', ['read failed', 'The loop ran in a subshell, so count changed only there', 'count is read only', '(( )) does not add'], 1, 'Pipelines.', 'Each part of a pipeline is a subshell.')
K.quiz('h', 'Why is for f in $(ls) a bad idea?', ['ls is slow', 'Names with spaces are split into separate words', 'It skips hidden files only', 'It is a syntax error'], 1, 'Word splitting.', 'Use for f in * instead.')
K.quiz('h', 'Which pair handles file names that contain newlines?', ['ls and for', 'find -print0 and read -d \'\'', 'cat and while', 'echo and cut'], 1, 'The NUL byte.', 'NUL cannot appear in a file name.')
K.quiz('x', 'Why can a loop calling sed on each of a million lines be slow?', ['sed is single threaded', 'Each sed call starts a new process', 'Loops have a limit', 'bash caches the output'], 1, 'Processes.', 'Starting a process each time costs far more than the work.')

K.calc('e', 'How many passes does for n in {1..12} make?', '12', 'Count the range.', ['The range is 1 to 12.', 'Both ends are included.', eq('12 passes')], check=12)
K.calc('e', '<code>for (( i = 10; i &gt; 0; i -= 4 ))</code>. How many passes?', '3', 'List the values.', ['i = 10, then 6, then 2.', 'Next would be −2, which fails i > 0.', eq('3 passes')], check=3)
K.calc('m', 'Two nested loops: the outer runs over 4 items, the inner over 5. How many times does the inner body run?', '20', 'Every pair.', ['Each outer pass runs the inner loop fully.', '5 inner passes per outer pass.', eq('4 × 5 = 20')], check=20)
K.calc('m', '<code>n=1; until (( n &gt;= 100 )); do (( n *= 3 )); done</code>. What is n afterwards?', '243', 'Powers of 3.', ['1, 3, 9, 27, 81.', '81 is below 100, so one more time.', eq('81 × 3 = 243')], check=243)
K.calc('m', 'for n in {1..10}, with continue when n is odd. How many times does the line after continue run?', '5', 'Even numbers only.', ['Odd numbers 1, 3, 5, 7, 9 are skipped.', 'Even numbers 2, 4, 6, 8, 10 reach the line.', eq('5')], check=5)
K.calc('h', 'A file has 6 lines and the last one has no final newline. How many passes does a plain while read -r line make?', '5', 'read returns 1 on the last line.', ['Lines 1 to 5 end with a newline.', 'Line 6 is read, but read returns 1, so the body is skipped.', eq('5 passes')], check=5)

K.must('for', '<code>for x in LIST; do ...; done</code>. LIST may be words, a glob, a brace range or "$@". <code>for (( i=0; i&lt;n; i++ ))</code> counts. shopt -s nullglob removes unmatched patterns.')
K.must('while and until', 'while CMD repeats while CMD succeeds, until while it fails, while true with break for a loop you leave from the inside.')
K.must('Reading lines', '<code>while IFS= read -r line; do ...; done &lt; file</code>. Set IFS=, and give several names to split fields. Use < <(cmd) rather than cmd | while to keep variables.')
K.must('Control', 'break leaves the loop, continue skips to the next pass, add a number for nested loops. done > file and done | cmd redirect the whole loop.')
K.must('Safe names', 'Loop over globs, never over $(ls). For any name use find -print0 | while IFS= read -r -d \'\' f.')

T = K.topic(
    slug='loops', topic='loops',
    step=(2, 'Decisions and loops', 'lx-script-2', 'Let scripts choose and repeat: if, test, [[ ]], (( )) and case, then for, while and until loops over files, lines and numbers.', 'Intermediate'),
    title='Loops: for, while and until', short='Loops', badge='2.2', minutes=50, added='2026-11-23',
    lead='Repeat work safely: for over words, files and ranges, the C-style for, while and until, reading files line by line, break and continue, and redirecting a whole loop.',
    desc='for over words, globs, brace ranges and "$@", the C-style for (( )), nullglob, while and until, while true with break, reading files with while IFS= read -r, splitting fields with IFS, the pipe subshell trap and < <( ), the missing last newline, break and continue with levels, done > file and done | sort, find -print0 with read -d, select menus and loop speed.',
    summary='for, C-style for, while and until, while read, break and continue.',
    keywords=['for loop', 'while loop', 'until', 'while read', 'read line by line', 'break', 'continue', 'nullglob', 'subshell', 'select', 'find -print0', 'IFS'],
    recap='<p>for walks a list built once before the loop, while and until repeat on a condition, while IFS= read -r reads lines exactly, break and continue steer the loop, and a whole loop can be redirected after done.</p>')
