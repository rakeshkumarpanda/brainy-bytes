# Power tools 2.3: awk. Records and fields, -F, $0 $1 $NF NR NF, patterns and actions, BEGIN and END, comparisons and
# regex matches, ranges, sums, averages, maximum, associative arrays, printf, if, loops, functions, -v, -f, OFS.
# Sources: POSIX awk (Shell and Utilities volume), mawk(1) and the GNU Awk User's Guide (gawk 5.3), A. V. Aho,
# B. W. Kernighan, P. J. Weinberger, "The AWK Programming Language" (1988, second edition 2023). Ubuntu and Debian
# install mawk as awk by default (update-alternatives), macOS ships the One True AWK.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('model', 'Lines, fields and the pattern { action } idea', f'''
<h3>The man with the ruler at the cash book</h3>
<p>Imagine an old office. On the desk lies a cash book with five columns: date, name, purpose, amount, signature. Beside it sits a clerk with a ruler. He puts the ruler under the first line, looks at it, and sees not a string of letters but five boxes. In box 2 is the name, in box 4 the amount. Then he moves the ruler down by one line. On a slip of paper beside him stands his task: &ldquo;Whenever box 3 says Coal, add up box 4.&rdquo; At the bottom of the page he writes the sum.</p>
<p>That is <code>awk</code>. It moves through a text line by line, just like sed. But for sed a line is a string of characters. For awk it is a row of boxes, and it can calculate with them.</p>
<p>The name is made of the first letters of three people, Aho, Weinberger and Kernighan, who wrote it in 1977. So it has nothing to do with the bird auk, although that is on the cover of a famous book about it.</p>
{fxs(fx('$0', 'the whole line', '$1 is the first field, $2 the second, $NF the last one.', key=True),
     fx('NR and NF', 'counters', 'NR is the number of the current line (record), NF the number of fields in it.'),
     fx('-F,', 'field separator', 'Default: runs of spaces and tabs. -F, splits at commas, -F: at colons.', key=True),
     fx('pattern { action }', 'a rule', 'If the pattern is true for a line, the action runs. No pattern: every line. No action: print the line.'))}
<p>Three things are enough to start with. <code>$1</code>, <code>$2</code>, <code>$3</code> are the boxes. <code>$0</code> is the whole line. And the instruction consists of two parts, <code>pattern {{ action }}</code>: when something is to be done and what.</p>
{play('lx-awk')}
<p>In the animation you see the ruler. Choose a file and a separator, and awk cuts the first lines into their boxes and labels them. Do try the wrong separator on purpose, a comma in a file with spaces. Then the whole line lies in box 1 and all the others are empty. You will see this picture again in real life, and then you will know what is wrong.</p>
{run('Picking columns', """awk '{print $1}' logs/app.log | head -n 3
awk '{print $3, $4}' logs/app.log | head -n 3
awk -F, '{print $1, $3}' marks.csv
awk -F: '{print $1, $7}' /etc/passwd | head -n 3
awk '{print NR, NF, $NF}' poem.txt""", note='The comma in print puts a space (the output separator) between values. Without the comma, values are glued together.')}
<p>In the first command there is no pattern, only an action. So it applies to every line. In the third there is <code>-F,</code>. The F stands for field separator, and here it is a comma. If you leave it out, awk separates at spaces, and it does so kindly: five spaces in a row count as one separation. That is exactly what you want with the outputs of <code>ls -l</code>, <code>ps</code> or <code>df</code>, in which the columns are padded with spaces so that they stand neatly one below the other. <code>cut</code> fails at this and awk does not.</p>
<p>The last command shows two words that awk fills in by itself. <code>NR</code> is the number of the current line, &ldquo;number of records&rdquo;. <code>NF</code> is the number of boxes in it, &ldquo;number of fields&rdquo;. And <code>$NF</code> is a nice little trick: if there are four boxes, <code>$NF</code> is <code>$4</code>, that is, the last one. In the poem this gives the last word of every line, star, are, high, sky. And with that you have, without having intended it, the rhymes.</p>
<p>The comma in <code>print $1, $3</code> puts a space in between. Without it the two stick together. That looks like a trifle and explains many a strange output.</p>
{note('Unlike cut, awk treats several spaces in a row as one separator, so it handles the columns of ps, df or ls -l output without trouble.', 'tip')}
''', kw=['awk', 'fields', 'records', '$0', '$1', '$NF', 'NR', 'NF', '-F', 'pattern action', 'Aho Weinberger Kernighan'])

K.lesson('patterns', 'Choosing lines: patterns, BEGIN and END', f'''
<h3>The doorman with a list of conditions</h3>
<p>In front of the curly brackets stands the condition. Only if it is met does awk do what is inside. If there is no condition, the action applies to all. And if there are no brackets, awk simply prints the line. This last rule is the reason why many awk programs are astonishingly short.</p>
{table(['Pattern', 'Selects', 'Example'], [
    ['<code>$3 &gt;= 80</code>', 'lines where field 3 is 80 or more', "<code>awk -F, '$3 &gt;= 80' marks.csv</code>"],
    ['<code>/ERROR/</code>', 'lines matching a regular expression', "<code>awk '/ERROR/' app.log</code>"],
    ['<code>$2 ~ /^ma/</code>', 'field 2 matches a regex (!~ for does not)', "<code>awk -F, '$2 ~ /^ma/'</code>"],
    ['<code>NR &gt; 1</code>', 'every line except the first', 'skip a header line'],
    ['<code>NR==2, NR==4</code>', 'a range from line 2 to line 4', "<code>awk 'NR==2, NR==4'</code>"],
    ['<code>a &amp;&amp; b</code>, <code>a || b</code>, <code>!a</code>', 'combine patterns', "<code>awk '$3 &gt; 70 &amp;&amp; $2 == \"maths\"'</code>"],
    ['<code>BEGIN</code>', 'runs once before the first line', 'print a heading, set FS'],
    ['<code>END</code>', 'runs once after the last line', 'print totals']])}
{run('Patterns at work', """awk -F, '$3 >= 85' marks.csv
awk '/ERROR/ {print $2, $4, $5}' logs/app.log
awk -F, '$2 == "maths" {print $1}' marks.csv
awk -F: '$3 == 0 {print $1, "has user ID 0"}' /etc/passwd
awk 'NR==2, NR==3' poem.txt
awk 'BEGIN {print "Report"} {n++} END {print n, "lines"}' notes.txt""", note='$3 == 0 compares the user ID field with 0, the superuser.')}
<p><code>awk -F, '$3 &gt;= 85' marks.csv</code> is a complete program. No bracket, no print. &ldquo;Show me the lines in which box 3 is at least 85.&rdquo; Remember how you had to describe the numbers from 80 to 99 with grep by their appearance: a comma, an 8 or a 9, any digit, the end. awk does not have to do that. It can really compare. And a pupil with 100 points would be found too.</p>
<p>But look at the first line of the output: <code>name,subject,score</code>. The heading has slipped through, although &ldquo;score&rdquo; is not a number. awk noticed that box 3 is not a number here, and then compared as text. In the order of the characters letters come after digits, and so &ldquo;score&rdquo; is &ldquo;larger&rdquo; than 85. That is logical and nobody wants it. The remedy is a second condition: <code>NR &gt; 1 &amp;&amp; $3 &gt;= 85</code>. &ldquo;From the second line onwards, and at least 85.&rdquo; You will be writing this <code>NR &gt; 1</code> often.</p>
<p><code>$3 == 0</code> with the password file looks for accounts with the user number 0. This is the number of the all powerful user. If there is anybody else besides root in the output, that is a reason to look very carefully. Administrators do this check regularly, and it is one line long.</p>
<p>There are two special conditions, and they are the most useful of all. <code>BEGIN</code> applies once, before the first line has been read. <code>END</code> applies once, after the last. The clerk puts his pen in order before he opens the book, and at the end he draws a line and writes the sum. The last command in the box shows all three parts: at the beginning print a heading, count at every line, at the end write down the result.</p>
{note('awk compares two values as numbers when both look like numbers (fields count as "looks like a number" when their text is numeric), and as text otherwise. So $3 >= 80 compares scores numerically, while $1 == "Asha" compares text.', 'tip')}
''', kw=['awk pattern', 'comparison', 'regex match', '~', '!~', 'NR > 1', 'range pattern', 'BEGIN', 'END', '&&', '||'])

K.lesson('calc', 'Calculating: sums, averages, counts and printf', f'''
<h3>The tally sheet</h3>
<p>Now comes what no other of the small tools can do. awk can remember something from one line to the next.</p>
{cmdtable([
    ("{ s += $3 } END { print s }", 'Total of a column', "awk -F, 'NR>1 {s+=$3} END {print s}' marks.csv"),
    ("END { print s / n }", 'Average: total divided by count', "awk -F, 'NR>1 {s+=$3; n++} END {print s/n}'"),
    ("$3 > max { max = $3 }", 'Largest value', "awk -F, 'NR>1 && $3>max {max=$3} END {print max}'"),
    ("{ c[$2]++ }", 'Count per group with an array', "awk -F, 'NR>1 {c[$2]++} END {for (k in c) print k, c[k]}'"),
    ("{ s[$1] += $3 }", 'Total per group', "awk -F, 'NR>1 {s[$1]+=$3} END {for (k in s) print k, s[k]}'"),
    ('printf "%-8s %5.1f\\n", a, b', 'Formatted output: width, decimals, alignment', "awk '{printf \"%-10s %3d\\n\", $1, NR}'")])}
{run('Numbers from marks.csv', """awk -F, 'NR > 1 {sum += $3} END {print "total", sum}' marks.csv
awk -F, 'NR > 1 {sum += $3; n++} END {print "average", sum / n}' marks.csv
awk -F, 'NR > 1 && $3 > max {max = $3; who = $1} END {print "best", who, max}' marks.csv
awk -F, 'NR > 1 {count[$2]++} END {for (s in count) print s, count[s]}' marks.csv | sort
awk -F, 'NR > 1 {total[$1] += $3} END {for (p in total) printf "%-6s %4d\\n", p, total[p]}' marks.csv | sort""", note='Variables start as 0 (or empty text), so sum += $3 needs no setup. An array such as count[$2] uses text as the index. The order of for (k in array) is not fixed, which is why the output goes through sort.')}
<p>Take the first one: <code>sum += $3</code> means &ldquo;add box 3 to what is in sum&rdquo;. Before the first line nobody has said how much is in sum. awk does not mind. A box that has never been used contains zero or nothing, depending on what is needed. For quick work this is wonderful. It has a drawback too: if you mistype and write <code>smu</code> somewhere, awk does not complain. It simply makes a new box, and your sum is wrong. So if a result is oddly zero, first look for a typing error in the name.</p>
<p>The third searches for the best. &ldquo;If box 3 is larger than the largest up to now, remember it, and remember who it was.&rdquo; This is precisely what you do yourself when you look for the highest price in a list. The eye wanders down, and in your head there is always the highest one so far.</p>
<h3>A drawer for every name</h3>
<p>The fourth command contains the idea that makes awk great. <code>count[$2]++</code>. Imagine a cupboard with labelled drawers. For every line awk reads the subject in box 2, goes to the drawer with this label, and puts a pebble in. If there is no drawer with this label yet, it makes one. At the end it goes through all the drawers and counts the pebbles.</p>
<p>Such a cupboard is called an associative array. The labels are not numbers but whatever text you like. Nobody had to tell awk beforehand which subjects there are. It found out by itself while reading.</p>
<p>In the last command it is not pebbles that go into the drawer but points. <code>total[$1] += $3</code>: into the drawer with the name of the pupil, add the points. In this way you get a total for each person. You have just done what other people build a pivot table in a spreadsheet for.</p>
<p><code>printf</code> then makes it neat. <code>%-6s</code> means: text, padded to six characters, aligned to the left. <code>%4d</code> means: whole number, four characters wide. Without this the columns dance.</p>
<p>And why is there a <code>sort</code> behind it. Because the cupboard has no order. When awk goes through the drawers, it takes them as they come, and they come differently in every version. If you need an order, make one yourself.</p>
{deep('printf formats in one table', '<p><code>%s</code> text, <code>%d</code> whole number, <code>%f</code> decimal (<code>%.2f</code> two decimals), <code>%e</code> scientific, <code>%x</code> hexadecimal, <code>%c</code> one character, <code>%%</code> a percent sign. A number after % sets the width, <code>-</code> aligns left, <code>0</code> pads with zeros: <code>%-10s</code>, <code>%05d</code>, <code>%8.2f</code>. printf never adds a newline by itself, so end the format with <code>\\n</code>.</p>')}
<h3>A second example: the coffee fund in Pori</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In an office in Pori there is a list beside the coffee machine. For every cup each person makes an entry: date, name, number of cups. Once a month Sirkka types it in, 340 lines, and then calculates who has to pay how much. She used to do it with a pocket calculator, name by name. In the evening her finger hurt, and three times a year somebody complained that the sum was wrong.</p>
<p>Then her colleague shows her a line: <code>awk -F, '{{cups[$2] += $3}} END {{for (n in cups) printf "%-10s %4d cups %6.2f euro\\n", n, cups[n], cups[n] * 0.35}}' coffee.csv | sort</code>. A drawer for every name, the cups go in, at the end multiplied by 35 cents.</p>
<p>It takes less than a second. In the output stand &ldquo;Ville&rdquo; and &ldquo;ville&rdquo; as two different people, and also &ldquo;Vile&rdquo;. The computer has made visible what had always got lost in the pocket calculator. Sirkka corrects the three lines, runs it again, and hangs up the list.</p>
<p>She keeps the line in a small file, with a comment in front saying what it does. From then on the evaluation takes a minute a month. And because everybody can see how the calculation is done, nobody complains any more.</p>
''', kw=['awk sum', 'average', 'maximum', 'associative array', 'count per group', 'printf', '%d', '%s', '%.2f', 'group by'])

K.lesson('programs', 'Real programs: if, loops, functions and options', f'''
<h3>From one line to a small program</h3>
<p>When a line becomes too long, you put the program in a file of its own. Then you can indent it, write comments in it, and find it again after a year. You start it with <code>awk -f program.awk data.csv</code>.</p>
{cmdtable([
    ('if (c) a; else b', 'Choose between two actions', "awk -F, 'NR>1 {if ($3>=80) print $1, \"A\"; else print $1, \"B\"}'"),
    ('for (i = 1; i <= NF; i++)', 'Loop over the fields of a line', "awk '{for (i=NF; i>0; i--) printf \"%s \", $i; print \"\"}'"),
    ('while (c) { ... }', 'Loop while a condition holds', "awk 'BEGIN {x=1; while (x<100) x*=2; print x}'"),
    ('next', 'Stop working on this line, go to the next one', "awk 'NR==1 {next} {print}'"),
    ('-v name=value', 'Pass a shell value into awk', "awk -v min=80 -F, '$3>=min' marks.csv"),
    ('-f prog.awk', 'Read the program from a file', 'awk -F, -f report.awk marks.csv'),
    ('$1 = $1; OFS', 'Rebuild the line with a new output separator', "awk -F, -v OFS='\\t' '{$1=$1; print}'"),
    ('function f(x) { ... }', 'Your own functions', "awk 'function sq(x) {return x*x} {print sq($1)}'"),
    ('length, substr, index, split, sub, gsub, toupper, tolower, sprintf', 'Built in functions for text', "awk '{print toupper(substr($1,1,1)) substr($1,2)}'")])}
{run('A small report program', """cat > report.awk << 'END'
BEGIN { FS = ","; print "Name    Subject  Score Grade" }
NR == 1 { next }
{
    grade = ($3 >= 85) ? "A" : ($3 >= 70) ? "B" : "C"
    printf "%-7s %-8s %5d %s\\n", $1, $2, $3, grade
    total += $3
}
END { printf "Average score: %.1f\\n", total / (NR - 1) }
END
awk -f report.awk marks.csv
awk -v min=80 -F, 'NR > 1 && $3 >= min {print $1, $3}' marks.csv
awk -F, -v OFS=' | ' '{$1 = $1; print}' marks.csv | head -n 3
awk '{gsub(/a/, "4"); print}' notes.txt""", note='cond ? x : y picks x when cond is true. Assigning a field ($1 = $1) makes awk rebuild the line with OFS. gsub replaces every match in the line, like sed s///g.')}
<p>Read the program like a work instruction for the clerk. Before the book is opened: the boxes are separated by commas, and please write the heading. At line 1: skip it, since those are only the names of the columns. <code>next</code> means &ldquo;on to the next line, forget the rest of the sheet&rdquo;. At every other line: decide on the mark, write the line neatly, add the points to the total. At the end: divide and write the average.</p>
<p>Between them is a construction with a question mark and a colon. It reads like this: is box 3 at least 85, then A. Otherwise: is it at least 70, then B. Otherwise C. It is a short form for &ldquo;if, then, otherwise&rdquo;.</p>
<p>And notice the end: <code>total / (NR - 1)</code>. NR is the number of the last line, 7. One of them was the heading, so there were 6 marks. If you forget the minus one, the average comes out too low, by an amount that hardly attracts attention. It is mistakes of this kind that you should be afraid of. Not the ones at which the program stops with a loud bang, but the quiet ones at which it hands you a plausible wrong number.</p>
<p>In the second command a value is handed in from outside with <code>-v min=80</code>. This is the right way to get something from the shell into awk. Beginners try to use shell variables with a dollar sign inside the program, and then the two dollar signs get muddled up: for the shell <code>$1</code> is the first argument, for awk it is the first box. That is also why the program is always in single quotation marks. They keep the shell out.</p>
<p>The third shows how you change the separator on output. <code>OFS</code> is the output field separator. The strange <code>$1 = $1</code> does not change anything in the content. It only prompts awk to put the line together again, and in doing so it uses the new separator. A knock on the table, so that the clerk writes the line out afresh.</p>
{note('Ubuntu and Debian install mawk as awk, many other distributions use GNU awk (gawk), and macOS uses the original "one true awk". Everything in this chapter works in all of them. gawk adds extras such as asort(), strftime() and --csv for quoted CSV fields.', 'tip')}
{lab('Reports with awk', [
    ('Print only the first field (the date) of every line of <code>logs/app.log</code>.', "awk '{print $1}' logs/app.log", [{'cmd': r'awk'}, {'out': '^2026-11-23\\n2026-11-23'}]),
    ('Print the name and score (fields 1 and 3) of <code>marks.csv</code>, comma separated input.', "awk -F, '{print $1, $3}' marks.csv", [{'cmd': r'awk\s+-F'}, {'out': '^name score\\nAsha 91'}]),
    ('Show the rows of <code>marks.csv</code> with a score below 75.', "awk -F, '$3 < 75' marks.csv", [{'cmd': r'awk'}, {'out': '^John,english,67\\nRavi,maths,72$'}]),
    ('Print the total of all scores (skip the header).', "awk -F, 'NR > 1 {s += $3} END {print s}' marks.csv", [{'cmd': r'awk'}, {'out': '^481$'}]),
    ('Print how many marks each student has, one line per student, sorted.', "awk -F, 'NR > 1 {c[$1]++} END {for (n in c) print n, c[n]}' marks.csv | sort", [{'cmd': r'awk.*\['}, {'out': '^Asha 2\\nJohn 1\\nMeera 1\\nRavi 2$'}]),
    ('Print the number of words in each line of <code>poem.txt</code>.', "awk '{print NF}' poem.txt", [{'cmd': r'NF'}, {'out': '^4\\n6\\n6\\n6$'}]),
    ('Print the user names of /etc/passwd whose user ID (field 3) is 1000 or more.', "awk -F: '$3 >= 1000 {print $1}' /etc/passwd", [{'cmd': r'awk\s+-F\s*:'}, {'out': '^asha\\nlearner$'}])])}
''', kw=['awk if', 'awk for loop', 'awk while', 'next', 'awk -v', 'awk -f', 'OFS', 'awk function', 'gsub', 'substr', 'split', 'mawk', 'gawk'])

K.lesson('levels', 'awk from school to research', f'''
<h3>Where awk stands among its neighbours</h3>
<p>You now know three tools that work line by line, and it helps to see them beside one another. <code>grep</code> answers &ldquo;which lines&rdquo;. <code>sed</code> answers &ldquo;change this text&rdquo;. <code>awk</code> answers &ldquo;calculate with these columns&rdquo;. Each could do some of the work of the others, and awk could even do almost everything on its own. But whoever reads your line later will understand at once what it is about if you take the one that was made for it.</p>
<p>And upwards there is a limit too. When your awk program grows longer than about thirty lines, needs dates, reads several different files or is to be maintained by a team, then it is time for a language like Python. awk is the pocket knife. It is always there and quick to hand. Nobody builds a house with it.</p>
{ladder(
    '<p>awk splits each line into numbered columns. print $1 shows the first column, a pattern such as $3 &gt; 50 chooses lines, END prints totals at the end, and arrays count things per group.</p>',
    '<p>An awk program is a sequence of pattern action pairs applied to each record. Fields split by FS, variables are untyped (string or number by context), arrays are associative, and BEGIN and END run outside the input loop. Comparisons are numeric when both sides are numeric strings.</p>',
    '<p>Implementations compile the program to an internal tree or byte code. mawk (Mike Brennan) is known for speed, gawk adds network sockets, profiling, namespaces and arbitrary precision with -M. Splitting records is the hot path, so fast implementations avoid creating fields that the program never reads. For very large files awk is often limited by disk speed, not by the CPU.</p>',
    '<p>awk inspired Perl (Larry Wall, 1987) and the idea of "little languages" described by Jon Bentley in 1986. The second edition of The AWK Programming Language (2023) added UTF-8 and CSV support to the one true awk. Data tools such as Miller, xsv and DuckDB command line queries continue the idea of querying text tables directly, now with typed columns and SQL.</p>')}
{scene('the disk alert', '<p>A monitoring alert says a disk is almost full. The engineer runs <code>df -P | awk \'NR&gt;1 &amp;&amp; $5+0 &gt; 80 {print $6, $5}\'</code> to list every file system above 80 percent use, then <code>du -sk /var/log/* | sort -n | tail -n 5</code> to find the biggest logs. $5+0 turns "85%" into the number 85.</p>')}
<p>The little trick with the <code>+0</code> in this story is worth remembering. In box 5 it says <code>85%</code>, and that is text because of the percent sign. If you add zero, awk is forced to see a number. It reads from the left as many digits as it finds, and ignores the rest. So 85% becomes 85, and you can compare.</p>
<h3>When a comma is not a separator</h3>
<p>There is one trap into which everybody falls once. In a file exported from a spreadsheet there may be a line such as <code>"Smith, Jane",Paris,42</code>. The comma inside the quotation marks belongs to the name. But awk does not know what quotation marks mean. It cuts at every comma, and so Jane lands in box 2, Paris in box 3 and the age in box 4. All the calculations after that are off by one box, in this line only. In a file with ten thousand lines you will not notice it by looking.</p>
<p>You can discover it with a small check that you should make a habit of. <code>awk -F, '{{print NF}}' file.csv | sort | uniq -c</code> counts how many boxes the lines have. If there is only one number in the output, everything is fine. If there are two, you know that something is wrong, and <code>awk -F, 'NF != 3' file.csv</code> shows you the lines in question. The newer versions of gawk also have the option <code>--csv</code>, which reads such files correctly.</p>
<h3>A wrong belief: this is an old tool for old people</h3>
<p>awk is nearly fifty years old, and people like to say that nobody needs it any more. In fact it is on every Linux and every Mac, without having to be installed. It starts in a few thousandths of a second and processes files of many gigabytes, because it never keeps more than one line in memory, apart from what you ask it to remember. In 2023 one of the original authors, Brian Kernighan, then over eighty, was still extending it so that it could handle modern scripts and CSV files. Tools do not grow old because of their year of birth. They grow old when there is something that does the same thing better, and for &ldquo;add up column three&rdquo; that has not come along yet.</p>
<h3>What you should take with you</h3>
<ul><li>awk sees every line as a row of boxes: <code>$1</code>, <code>$2</code>, the last one <code>$NF</code>, the whole line <code>$0</code>.</li><li>A program consists of <code>pattern {{ action }}</code>. Without a pattern it applies to every line, without an action the line is printed.</li><li><code>BEGIN</code> before, <code>END</code> after. In between you can add up and count.</li><li><code>count[$2]++</code> makes a drawer for every value. That is how you count and total by group.</li><li>Skip the heading with <code>NR &gt; 1</code>, and check with <code>NF</code> whether all the lines have the same number of boxes.</li></ul>
<p>Something for today: write down on paper your expenses of the last three days, one per line, with a comma: what for, how much. Type it in, and let awk give you the total and the total for each purpose. Then add a line in which the purpose is written with a capital letter, and see what happens. You will then think of Sirkka and Ville.</p>
''', kw=['awk implementation', 'mawk', 'gawk', 'one true awk', 'Perl', 'little languages', 'CSV', 'UTF-8', 'Miller', 'DuckDB'])

K.quiz('e', "What does awk '{print $1}' file print?", ['The first line', 'The first field of every line', 'The whole file', 'The number of lines'], 1, 'Fields.', '$1 is the first field of each line.')
K.quiz('e', 'Which variable holds the number of the current line?', ['NF', 'NR', 'FS', '$0'], 1, 'Number of Record.', 'NR counts records read so far.')
K.quiz('e', 'Which option tells awk that fields are separated by commas?', ['-d,', '-F,', '-t,', '-s,'], 1, 'Field separator.', '-F sets FS.')
K.quiz('e', 'What is $NF?', ['The number of fields', 'The last field of the line', 'The first field', 'The file name'], 1, 'Field number NF.', 'NF is the field count, so $NF is the last field.')
K.quiz('m', "What does awk -F, '$3 >= 80' marks.csv print?", ['Only field 3', 'Whole lines where field 3 is 80 or more', 'The number 80', 'Nothing, an action is missing'], 1, 'No action means print.', 'A pattern without an action prints the matching line.')
K.quiz('m', 'Where do you print a total after all lines are read?', ['In BEGIN', 'In END', 'In the first rule', 'With NR==1'], 1, 'After the last line.', 'END runs once after all input.')
K.quiz('m', 'How do you skip the header line of a CSV in awk?', ['NR > 1', 'NF > 1', '$1 != 1', 'BEGIN'], 0, 'Line numbers.', 'NR > 1 is true for every line except the first.')
K.quiz('m', "What does awk -F, 'NR>1 {c[$2]++} END {for (k in c) print k, c[k]}' do?", ['Sums field 2', 'Counts how many lines have each value of field 2', 'Prints field 2', 'Sorts the file'], 1, 'Arrays with text keys.', 'c[$2]++ increases a counter per distinct value.')
K.quiz('m', "Why is cut -d' ' poor for ps output, while awk works?", ['cut is slower', 'cut treats each space as a separator, awk treats runs of spaces as one', 'awk knows ps', 'cut cannot read pipes'], 1, 'Several spaces.', 'awk splits on runs of blanks by default.')
K.quiz('h', 'What does printf print with the format %-6s|%4.1f followed by a newline, for the values ab and 3.14159?', ['ab    | 3.1', 'ab|3.14', '    ab|3.1', 'ab | 3.14159'], 0, 'Left align 6, width 4, one decimal.', '%-6s pads "ab" to 6 on the right, %4.1f gives " 3.1".')
K.quiz('h', 'Why should you pass shell values with awk -v rather than inside the program text?', ['It is faster', 'It avoids quoting problems and code injection when the value contains special characters', 'awk cannot read the shell', 'It is required'], 1, 'Clean separation.', '-v passes data as data, not as program text.')
K.quiz('h', 'In what order does for (k in arr) visit the keys?', ['Sorted', 'Insertion order', 'Unspecified, it depends on the awk version', 'Reverse'], 2, 'Not defined by POSIX.', 'Pipe the output through sort when order matters.')
K.quiz('x', "In awk, '10' < '9' with both from fields compares how?", ['As text, so true', 'As numbers, so false, because both look numeric', 'It is an error', 'Randomly'], 1, 'Strnum values.', 'Field values that look like numbers compare numerically.')

K.calc('e', 'The scores after the header in marks.csv are 91, 78, 85, 67, 72, 88. What does a sum of $3 print?', '481', 'Add them.', ['91 + 78 = 169.', '169 + 85 + 67 = 321.', eq('321 + 72 + 88 = 481')], check=481)
K.calc('e', 'A line "Like a diamond in the sky" has how many fields with the default separator?', '6', 'Count the words.', ['Words: Like, a, diamond, in, the, sky.', 'Each word is one field.', eq('NF = 6')], check=6)
K.calc('m', 'Average of the six scores 91, 78, 85, 67, 72, 88, rounded to one decimal, times 10 (so 80.2 becomes 802).', '802', 'Total over count.', ['Total: 481.', 'Count: 6.', 'Average: 481 ÷ 6 = 80.17, rounded 80.2.', eq('80.2 × 10 = 802')], check=802)
K.calc('m', "/etc/passwd lines have 7 fields. awk -F: '{n += NF} END {print n}' on a file of 30 lines prints?", '210', 'Fields per line times lines.', ['Fields per line: 7.', 'Lines: 30.', eq('7 × 30 = 210')], check=210)
K.calc('m', 'Ravi has scores 78 and 72. What does total[$1] += $3 hold for Ravi at the end?', '150', 'Add his rows.', ['First row: 78.', 'Second row: 72.', eq('78 + 72 = 150')], check=150)
K.calc('h', 'df shows Use% values 85%, 40%, 92% and 81%. How many lines does awk \'$5+0 > 80\' keep (ignore the header)?', '3', '$5+0 turns 85% into 85.', ['Values: 85, 40, 92, 81.', 'Above 80: 85, 92 and 81.', eq('3 lines')], check=3)

K.must('Fields', '$0 whole line, $1 first field, $NF last, NF field count, NR line number. -F, or -F: change the separator.')
K.must('Rules', 'pattern { action }. No pattern: every line. No action: print. BEGIN before input, END after it.')
K.must('Patterns', 'Comparisons ($3 >= 80), regex (/ERROR/, $2 ~ /x/), NR > 1 to skip a header, ranges NR==2,NR==4, && || !.')
K.must('Numbers', 'Variables start at 0. Sum in a rule, print in END. Arrays with text keys count or total per group.')
K.must('Programs', 'printf for neat columns, if and loops, -v to pass values, -f for program files, $1=$1 with OFS to rebuild lines.')

T = K.topic(
    slug='awk', topic='awk',
    step=(2, 'Searching and editing text', 'lx-power-2', 'Find lines with grep and regular expressions, change text with sed, and turn columns into reports with awk.', 'Intermediate'),
    title='awk: columns, patterns and reports', short='awk', badge='2.3', minutes=50, added='2026-11-23',
    lead='Use awk to pick columns, filter rows with conditions, add up numbers, count per group and print neat reports, from one line commands to small programs in a file.',
    desc='Records and fields, $0 $1 $NF, NR and NF, -F, pattern action rules, BEGIN and END, comparisons and regex patterns, ranges, sums, averages and maximums, associative arrays, printf formats, if and loops, next, -v and -f, OFS, built in text functions, mawk, gawk and the one true awk.',
    summary='Fields and -F, patterns, BEGIN and END, sums, arrays, printf and small awk programs.',
    keywords=['awk', 'columns', 'fields', 'NR', 'NF', 'BEGIN', 'END', 'printf', 'associative array', 'sum column', 'report', 'gawk', 'mawk'],
    recap='<p>awk splits lines into fields and runs pattern { action } rules. Use -F for separators, NR &gt; 1 to skip headers, END for totals, arrays to group, printf for reports.</p>')
