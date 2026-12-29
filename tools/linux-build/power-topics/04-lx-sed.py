# Power tools 2.2: sed, the stream editor. The cycle and pattern space, s///flags, & and groups, other delimiters,
# addresses and ranges, d p q i a c y =, -n -E -i. Sources: GNU sed manual (4.9), sed(1), POSIX sed (2024 edition
# added -E), L. E. McMahon, "SED: A Non-interactive Text Editor", Bell Labs, 1978. BSD and macOS sed -i takes a
# required suffix argument (FreeBSD sed(1)).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('idea', 'A stream editor: how sed works', f'''
<h3>The woman at the conveyor belt</h3>
<p>In a jam factory the jars travel past on a belt. Beside it stands a worker with a sheet of instructions. She takes the first jar in her hand, reads the sheet from top to bottom, does what is written there, and puts the jar back on the belt. Then she takes the next one. On the sheet it says: &ldquo;If the lid is crooked, straighten it.&rdquo; &ldquo;If the jar is number one of the crate, stick a red dot on it.&rdquo; She never sees all the jars at once. She always has exactly one in her hand.</p>
<p>This is how <code>sed</code> works. The name stands for stream editor. A normal editor opens a file, shows it to you, and waits. sed does not wait and shows nothing. Text flows past, line by line, and to every line it applies your instructions.</p>
<p>The place where the line lies while it is being worked on is called the pattern space. It is the hand of the worker. There is always one line in it.</p>
{steps('One sed cycle, repeated for every line', [
    'Read the next line into the pattern space (without its newline).',
    'Run each command of the script in order, if its address selects this line.',
    'At the end of the script print the pattern space, unless -n was given.',
    'Empty the pattern space and start again with the next line.'])}
<p>Read these four steps twice, especially the third. sed gives out every line at the end of its own accord, whether it has been changed or not. The worker puts every jar back, including the ones on which there was nothing to do. If you do not want this, you say <code>-n</code>, and then only what you expressly tell it to print will come out. Half of all difficulties with sed come from people not knowing this one sentence.</p>
{play('lx-sed')}
<p>Let the animation run line by line. You see how the line comes into the hand, how one instruction after another looks at it, and how it is put down at the end. Try <code>2d</code>, then <code>-n</code> with <code>2p</code>, then <code>2p</code> without <code>-n</code>. The last one shows line 2 twice. Once because you ordered it, and once because sed gives everything out at the end anyway. If you have seen this once, you will never puzzle over it again.</p>
{run('Three small scripts', """sed 's/apple/APPLE/' fruits.txt
sed '1d' marks.csv
sed -n '2,3p' poem.txt""", note='The first changes the first apple on each line. The second deletes line 1, the header. The third prints only lines 2 and 3, because -n switches off the automatic printing.')}
<p>Three sheets of instructions, each very short. The first says: &ldquo;Replace apple with APPLE.&rdquo; The second says: &ldquo;Throw line 1 away.&rdquo; The third says: &ldquo;Say nothing by yourself, but print lines 2 to 3.&rdquo; In all three the file on the disk is untouched at the end. sed read it and gave a changed copy to the screen. This is an important comfort. You can try things out to your heart&rsquo;s content, and nothing happens to the original.</p>
<h3>Why anybody needs such a thing</h3>
<p>You have an editor, after all, and an editor can search and replace. That is true, for one file. But imagine three hundred. Or a change that has to be made on forty computers in exactly the same way. Or a script that changes a setting at night, when nobody is sitting there. An editor needs a person with eyes and hands. sed needs one line that somebody has thought about once.</p>
''', kw=['sed', 'stream editor', 'pattern space', 'sed cycle', 'McMahon', 'non interactive'])

K.lesson('subst', 'Find and replace: the s command', f'''
<h3>The stamp with two fields</h3>
<p>Of all the instructions one is used far more often than all the others together. It is called <code>s</code>, for substitute, and looks like this: <code>s/old/new/</code>. Three slashes, and between them two fields. In the left one stands what is to be searched for, in the right one what is to be put in its place.</p>
{cmdtable([
    ("s/cat/dog/", 'Replace the first cat on each line', "sed 's/cat/dog/' pets.txt"),
    ("s/cat/dog/g", 'Replace every cat on each line (global)', "sed 's/a/A/g' notes.txt"),
    ("s/cat/dog/2", 'Replace only the second match on each line', "sed 's/a/X/2' fruits.txt"),
    ("s/cat/dog/I", 'Ignore case (GNU)', "sed 's/error/ERR/I' app.log"),
    ("s/milk/oat &/", '&amp; in NEW stands for the whole match', "sed 's/[0-9]*%/(&)/' app.log"),
    ("s|/usr|/opt|", 'Any character can be the delimiter, handy for paths', "sed 's|/home|/srv|' file"),
    ("s/^/# /", 'Insert text at the start of every line', "sed 's/^/# /' config"),
    ("s/ *$//", 'Remove spaces at the end of lines', "sed 's/ *$//' file"),
    ("-E 's/(a)(b)/\\2\\1/'", 'With -E, ( ) capture groups, <code>\\1</code> and <code>\\2</code> put them back', "sed -E 's/(.*),(.*)/\\2 \\1/' f")])}
<p>What stands on the left is a pattern in the language of the last chapter. Everything that you learned there applies: the roof, the dollar, the dot, the brackets. What stands on the right is simple text, with two exceptions. <code>&amp;</code> stands for &ldquo;what you have just found&rdquo;. And <code>\\1</code>, <code>\\2</code> and so on stand for the pieces that you have put in round brackets on the left.</p>
{run('Substitutions for real', """sed 's/a/A/' notes.txt
sed 's/a/A/g' notes.txt
sed 's/milk/oat &/' notes.txt
sed 's/^/> /' poem.txt
sed 's|/home/|/srv/|' /etc/passwd | tail -n 1
sed -E 's/([0-9]{4})-([0-9]{2})-([0-9]{2})/\\3.\\2.\\1/' logs/app.log | head -n 2""", note='Without g only the first match on each line changes. The last command reorders the date into day.month.year using three capture groups.')}
<p>Go through this box slowly, since each command shows a small thing of its own.</p>
<p>In the first, &ldquo;Call grandma&rdquo; becomes &ldquo;CAll grandma&rdquo;. Only one a was replaced, although there are three. sed does it once per line and is then satisfied. In the second there is a <code>g</code> at the end, for global, and now all of them are caught. Forgetting the <code>g</code> is the most frequent mistake with sed. It is hard to spot, because everything looks right in the lines in which the word occurs only once.</p>
<p>In the third you see the <code>&amp;</code>. &ldquo;Replace milk with oat and what you found.&rdquo; So milk becomes oat milk. This is useful if you want to put something around a word without throwing the word away.</p>
<p>The fourth is pretty. The <code>^</code> is the beginning of the line, and there is nothing there that you could replace. So sed inserts something, a <code>&gt; </code> in front of every line, as in an answer to a mail.</p>
<p>In the fifth there are no slashes but vertical lines. This is allowed. Whatever comes directly after the <code>s</code> is the separator. Take a different one whenever slashes occur in your text, for example in paths. Otherwise you would have to put a backslash in front of every one, and the result looks like a broken fence.</p>
<p>And the last one is a small piece of magic. The brackets catch the year, the month and the day. On the right they are put together again in a different order, <code>\\3.\\2.\\1</code>. From 2026-11-23 comes 23.11.2026. Nobody had to calculate. Three pieces were picked up and laid down again in a different order.</p>
{note('Put sed scripts in single quotes, so the shell does not touch $, * or backslashes. If the replacement itself contains the delimiter, choose another one: s|a/b|c/d| is easier to read than escaping every slash with a backslash.', 'tip')}
<h3>A second example: the names that were the wrong way round</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The archive of a gliding club in the west of Poland has a list with 870 members going back to the fifties, and in each line it says &ldquo;Kowalska, Hanna&rdquo;. For the invitations to the anniversary they need &ldquo;Hanna Kowalska&rdquo;. Two volunteers have offered to type the list out again, and have calculated two weekends for it.</p>
<p>Tymon thinks about what a line looks like. First comes something without a comma. Then a comma and a space. Then the rest. In the language of the patterns that is <code>([^,]*), (.*)</code>. The first bracket catches everything that is not a comma, the second catches the rest. And then the other way round: <code>sed -E 's/([^,]*), (.*)/\\2 \\1/' members.txt</code>.</p>
<p>He does not write anything into the file yet. He only looks at the output and scrolls through it. At line 212 it says &ldquo;Piotr, jun. Nowak&rdquo;. In the list there was &ldquo;Nowak, Piotr, jun.&rdquo;, a line with two commas. The first bracket stops at the first comma, and everything behind it moves to the front. He finds eleven of these cases and corrects them by hand. The other 859 are right.</p>
<p>This is a typical result. The tool does 98 per cent in a second, and the human being uses their eyes for the rest. Two weekends became half an hour. And because he looked before he saved, eleven guests did not receive an odd letter.</p>
''', kw=['s command', 'substitute', 's///g', 'global', '&', 'capture group', '\\1', 'delimiter', 'sed -E', 'find and replace'])

K.lesson('address', 'Choosing lines: addresses, d, p and friends', f'''
<h3>&ldquo;Only the jars from crate two&rdquo;</h3>
<p>Up to now each instruction applied to every line. But often you want to do something only at a certain place. So you write an address in front of it. It says for which lines the instruction is meant. On the sheet of the worker it now says not just &ldquo;stick a dot on it&rdquo; but &ldquo;with jar number 2: stick a dot on it&rdquo;.</p>
{table(['Address', 'Selects', 'Example'], [
    ['<code>3</code>', 'line 3', "<code>sed '3d'</code>"],
    ['<code>$</code>', 'the last line', "<code>sed -n '$p'</code>"],
    ['<code>/regex/</code>', 'lines matching the regex', "<code>sed '/^#/d'</code> drops comment lines"],
    ['<code>2,5</code>', 'lines 2 to 5', "<code>sed -n '2,5p'</code>"],
    ['<code>/start/,/end/</code>', 'from a line matching start to the next line matching end', "<code>sed '/BEGIN/,/END/d'</code>"],
    ['<code>addr!</code>', 'every line NOT selected', "<code>sed '/maths/!d'</code> keeps maths lines"]])}
<p>There are really only three kinds. A number means this line. A pattern between slashes means every line in which it occurs. And two of them with a comma mean from here to there. On top of that there is the <code>$</code> for the last line and the <code>!</code> for &ldquo;all except these&rdquo;.</p>
<p>After the address comes the letter that says what is to be done.</p>
{cmdtable([
    ('d', 'Delete the line (nothing printed, next cycle starts)', "sed '/^$/d' file"),
    ('p', 'Print the line now (use with -n)', "sed -n '/ERROR/p' app.log"),
    ('q', 'Quit after this line', "sed '10q' big.log"),
    ('i\\ text', 'Insert a line before', "sed '1i\\ name,score' data"),
    ('a\\ text', 'Append a line after', "sed '$a\\ END' file"),
    ('c\\ text', 'Change (replace) the whole line', "sed '3c\\ new line' file"),
    ('y/abc/xyz/', 'Translate characters, like tr', "sed 'y/abc/ABC/' file"),
    ('=', 'Print the line number', "sed -n '$=' file counts lines"),
    ('cmd1; cmd2', 'Several commands, or -e cmd1 -e cmd2', "sed '/INFO/d; s/ERROR/ALERT/'")])}
{run('Addresses at work', """sed -n '/ERROR/p' logs/app.log
sed '/INFO/d' logs/app.log
sed -n '$p' poem.txt
sed '/maths/!d' marks.csv
sed '/WARN/,/ravi/d' logs/app.log
sed '1i\\Shopping list:' notes.txt
sed -n '$=' fruits.txt
sed '2q' poem.txt""", note='/WARN/,/ravi/d deletes a block from the WARN line down to the line with ravi. sed -n \'$=\' prints the number of the last line, which is the line count.')}
<p><code>sed -n '/ERROR/p'</code> looks familiar to you. It does the same as grep. Here you see how the two are related: both come from the same old editor <code>ed</code>. And <code>sed '/INFO/d'</code> does what <code>grep -v</code> does. Nobody would write it like this if that were all. But sed can throw lines away and change others in the same pass.</p>
<p><code>sed '/maths/!d'</code> reads like this: with all lines in which maths does not occur, delete. So the maths ones remain. A double negative, a little like &ldquo;do not let anybody in who is not on the list&rdquo;.</p>
<p>Now the most interesting one: <code>sed '/WARN/,/ravi/d'</code>. From the line with WARN up to and including the line with ravi everything disappears. Please notice that you did not need to know the line numbers. You described the beginning and the end. This is how people cut a section out of a configuration file, &ldquo;from the line [mail] to the next empty line&rdquo;. A trap goes with it: if the second pattern never comes, sed goes on deleting to the end of the file. It has seen the beginning, waits for the end, and it does not arrive. So always look at the output first.</p>
<p><code>sed '2q'</code> stops after two lines. It does the same as <code>head -n 2</code>. With a gigantic file this is worth knowing, because sed really does stop and does not read on to the end.</p>
<h3>Several instructions on one sheet</h3>
<p>You may write several instructions on one sheet. Either with <code>-e</code> in front of each, or separated by semicolons, for example <code>sed '1d;s/a/A/'</code>. The worker reads the sheet from top to bottom for every line. So the second instruction already sees what the first has done.</p>
<p>This sounds harmless and sometimes leads to surprises. Suppose you want to swap two words, cat and dog. You write: replace cat with dog, and then dog with cat. The result contains only cats. The first instruction turned every cat into a dog, and the second turned all the dogs, the old and the new, into cats. If you really want to swap, you need an intermediate station, a word that occurs nowhere else. First cat into XXX, then dog into cat, then XXX into dog. It is like with two glasses, one with milk and one with juice. If you want to exchange the contents, you need a third glass.</p>
''', kw=['address', 'range', '/regex/', '$', 'negation !', 'd delete', 'p print', 'sed -n', 'q quit', 'insert', 'append', 'change', 'y command'])

K.lesson('inplace', 'Editing files in place: sed -i', f'''
<h3>Now for real</h3>
<p>So far sed has only shown you what a changed file would look like. With <code>-i</code>, for in place, it writes the result back into the file.</p>
{cmdtable([
    ("sed -i 's/a/b/' FILE", 'Change FILE in place (GNU sed)', "sed -i 's/8080/9090/' app.conf"),
    ("sed -i.bak 's/a/b/' FILE", 'Change FILE and keep the original as FILE.bak', "sed -i.bak 's/old/new/' site.conf"),
    ("sed -i '' 's/a/b/' FILE", 'The same on macOS and BSD, where -i needs a suffix argument (empty here)', "sed -i '' 's/x/y/' f"),
    ("sed -i '/^#/d' FILE", 'Delete all comment lines from FILE', "sed -i '/^#/d' list.txt")])}
<p>It helps to know what happens in this moment. sed does not change the file on the spot. It writes a new one next to it, with the changed text, and at the very end it gives the new one the old name. The old one is then gone. For you this looks the same. But two things follow from it. If the computer crashes in the middle, the old file is still whole. And if there is a second name for the file, a hard link from the chapter on files, then this second name goes on pointing at the old content. That surprises people about once in their lives, and then thoroughly.</p>
{run('Change a file and keep a backup', """cp notes.txt todo.txt
sed -i.bak 's/grandma/the doctor/' todo.txt
cat todo.txt
cat todo.txt.bak
sed -i -e 's/Buy/Get/' -e '$a\\Walk the dog' todo.txt
cat todo.txt""", note='The .bak file holds the version from before the change. Two -e scripts run one after the other on each line.')}
<p>Look at the <code>.bak</code>. You write it directly behind the <code>-i</code>, without a space, and sed puts the old version aside under this name. It costs you four characters. One day it will save you an evening.</p>
{steps('A safe routine for editing real configuration files', [
    'Run the sed command without -i first and read the output.',
    'Check that only the intended lines changed, for example with diff: <code>sed \'s/a/b/\' f | diff f -</code>.',
    'Run it again with -i.bak, so a copy of the original remains.',
    'Test the service, then delete the .bak file when you are happy.'])}
<p>This routine is the actual content of the lesson. Look, compare, with a copy, test. In particular the second step with <code>diff</code> is worth getting used to. It shows you only the lines that would be different. If you expected one line and see fourteen, your pattern was too greedy, and you have lost nothing.</p>
<p>Anyone who works on a Mac should know one thing. The sed there comes from another family and demands that something stands after the <code>-i</code>, even if it is only a pair of empty quotation marks: <code>sed -i '' 's/a/b/' file</code>. The same line does something different on Linux. This is a regular source of confusion in teams with different computers.</p>
{lab('Edit text with sed', [
    ('Print <code>notes.txt</code> with every lower case a changed to A.', "sed 's/a/A/g' notes.txt", [{'cmd': r'sed'}, {'out': 'CAll grAndmA'}]),
    ('Print <code>marks.csv</code> without its first line, using sed.', "sed '1d' marks.csv", [{'cmd': r'sed'}, {'out': '^Asha,maths,91'}]),
    ('Print only line 3 of <code>poem.txt</code>.', "sed -n '3p' poem.txt", [{'cmd': r'sed\s+-n'}, {'out': '^Up above the world so high$'}]),
    ('Show <code>logs/app.log</code> without its INFO lines.', "sed '/INFO/d' logs/app.log", [{'cmd': r'sed'}, {'out': '^2026-11-23 09:01:12 WARN'}]),
    ('Print the log with every date rewritten from 2026-11-23 to 23.11.2026 (use -E and groups).', "sed -E 's/([0-9]{4})-([0-9]{2})-([0-9]{2})/\\3.\\2.\\1/' logs/app.log", [{'cmd': r'sed\s+-E'}, {'out': '^23\\.11\\.2026 09:00:01'}]),
    ('Change milk to bread inside <code>notes.txt</code> itself, keeping a backup <code>notes.txt.bak</code>.', "sed -i.bak 's/milk/bread/' notes.txt", [{'has': ['notes.txt', 'Buy bread']}, {'has': ['notes.txt.bak', 'Buy milk']}]),
    ('Put <code># </code> in front of every line of <code>poem.txt</code>, in place.', "sed -i 's/^/# /' poem.txt", [{'has': ['poem.txt', '# Twinkle']}, {'has': ['poem.txt', '# Like a diamond']}])])}
<h3>A second example: one line on thirty tills</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A chain of bakeries around Jelgava has thirty tills, and each of them runs on Linux. In a settings file it says <code>vat=12</code>, and on the first of January the rate is to change. Raitis has the task of arranging it so that it happens at night.</p>
<p>His first draft is <code>sed -i 's/12/5/' till.conf</code>. He tries it out without <code>-i</code> and with <code>diff</code>, as the routine demands. Two lines change. The second is the address of the server, <code>10.0.12.7</code>, which would have become <code>10.0.5.7</code>. None of the thirty tills would have found its server in the morning.</p>
<p>So he makes the pattern more precise: <code>s/^vat=12$/vat=5/</code>. The beginning of the line, exactly this text, the end of the line. Now one line changes. He adds <code>-i.bak</code>, sends it to one till first, sells himself a roll there, looks at the receipt, and only then does the other twenty-nine.</p>
<p>You see where the care lies. Not in the command, which is one line long. It lies in the roof and the dollar at the edges, and in the habit of looking first.</p>
''', kw=['sed -i', 'in place', 'sed -i.bak', 'backup', 'macOS sed', 'BSD sed', 'multiple -e', 'config edit'])

K.lesson('levels', 'sed from school to research', f'''
<h3>A small second pocket</h3>
<p>Besides the hand, the worker also has a pocket in her apron. In it she can put a line and take it out again later. In sed it is called the hold space. With it you can, for example, output a file in reverse order, or join each line with the next one. There are people who have programmed whole games with it, because it is possible. In everyday life you hardly need it. If you find that you want to remember things from several lines, that is a sign that you should change to <code>awk</code>, and that is what the next chapter is about.</p>
{ladder(
    '<p>sed changes text line by line. s/old/new/ replaces the first match, s/old/new/g every match, d deletes lines, -n with p prints chosen lines, and -i saves the change into the file.</p>',
    '<p>sed applies a script to each input line in the pattern space. Commands take zero, one or two addresses (line numbers, $, regular expressions, ranges, negation). The s command supports flags g, p, N and I, &amp; and back references, and -E selects extended regular expressions.</p>',
    '<p>Besides the pattern space sed has a <b>hold space</b>, a second buffer. h and H copy or append the pattern space to it, g and G copy it back, x swaps them, and N appends the next input line. With branches (b, t, labels) sed is Turing complete: people have written a calculator and even games in it. GNU sed -i writes to a temporary file in the same folder and renames it, so the file gets a new inode and hard links to the old one keep the old content.</p>',
    '<p>sed belongs to the family of line based editors that started with QED and ed in the 1960s and 1970s. Structural regular expressions (Rob Pike, 1987, used in the sam editor) generalised the idea from lines to arbitrary text structure. Research on program synthesis, such as FlashFill in Excel (Gulwani, 2011), learns such text transformations from a few examples instead of a hand written script.</p>')}
{scene('the domain move', '<p>A company moves its website from http to https and from old.example.com to example.com. An engineer previews the change on 300 HTML files with <code>grep -rl old.example.com site/ | xargs sed -n \'s|http://old.example.com|https://example.com|gp\'</code>, checks the result, then runs the same with <code>sed -i.bak</code>. Five minutes of work instead of opening 300 files by hand.</p>')}
<h3>A wrong belief: sed understands what is in the file</h3>
<p>sed sees characters. It does not know what a setting is, or a table, or a web page. If you replace <code>port 80</code> with <code>port 81</code>, then <code>port 8080</code> also becomes <code>port 8180</code>, because 80 is in it. For files with a strict structure, such as JSON or YAML, there are tools that know this structure, <code>jq</code> and <code>yq</code> for instance. They are the better choice as soon as it is about more than a simple line. You would not adjust the hand of a watch with a hammer either, although it could be done.</p>
<p>The other way round it is just as true. For a simple file with one setting per line sed is quicker, is there on every computer, and needs no explanation. The question to ask yourself is always the same: does the line that I mean look so distinctive that I can describe it without a mix up? If so, take sed.</p>
<h3>What you should take with you</h3>
<ul><li>sed takes one line at a time in its hand, reads your sheet of instructions, and gives the line out at the end.</li><li><code>s/old/new/g</code> replaces. Without the <code>g</code> only the first one in every line.</li><li>An address in front says where: a number, a <code>/pattern/</code>, a range with a comma, <code>$</code> for the last, <code>!</code> for all the others.</li><li>Without <code>-i</code> nothing happens to the file. With <code>-i.bak</code> the old one is kept.</li><li>Make the pattern so precise that it hits only what you mean. <code>^</code> and <code>$</code> cost two characters.</li></ul>
<p>Something for today: make a copy of <code>marks.csv</code>, and change the commas in it into semicolons, so that a spreadsheet in a country with decimal commas can open it. Look first without <code>-i</code>. Then with. And then answer from memory what would have happened if you had forgotten the <code>g</code>. Try it out and compare.</p>
''', kw=['hold space', 'N', 'h H g G x', 'branch', 'Turing complete', 'inode', 'structural regular expressions', 'FlashFill'])

K.quiz('e', 'What does sed \'s/cat/dog/\' do on each line?', ['Deletes cat', 'Replaces the first cat with dog', 'Replaces every cat', 'Counts cats'], 1, 'Substitute once.', 'Without g only the first match on each line is replaced.')
K.quiz('e', 'Which flag replaces every match on a line?', ['p', 'g', 'i', 'n'], 1, 'Global.', 'g makes the substitution global within the line.')
K.quiz('e', 'Does sed change the file by default?', ['Yes, always', 'No, it prints the result to stdout', 'Only for .txt files', 'Only as root'], 1, 'Stream editor.', 'Only -i writes back into the file.')
K.quiz('e', 'Which command deletes line 1?', ["sed '1d'", "sed 'd1'", "sed '1p'", "sed -n 1"], 0, 'Address then command.', 'The address 1 selects line 1, d deletes it.')
K.quiz('m', 'Which prints only lines that contain ERROR?', ["sed '/ERROR/p'", "sed -n '/ERROR/p'", "sed '/ERROR/d'", "sed 's/ERROR//'"], 1, 'Turn off auto print.', 'Without -n every line would print and the matches twice.')
K.quiz('m', 'In sed \'s/[0-9]*%/(&)/\', what does & stand for?', ['A literal ampersand', 'The whole text that matched', 'The line number', 'A newline'], 1, 'The match.', '& in the replacement is the matched text.')
K.quiz('m', 'You must replace /usr/local with /opt. Which is easiest to read?', ['Put a backslash before every slash of the paths', "sed 's|/usr/local|/opt|'", "sed 'y/usr/opt/'", "sed '/usr/d'"], 1, 'Change the delimiter.', 'Any character can follow s as the delimiter, so the slashes in the paths need no escaping.')
K.quiz('m', 'What does sed \'/maths/!d\' marks.csv print?', ['Lines without maths', 'Only the lines containing maths', 'Nothing', 'Line numbers'], 1, '! inverts the address.', 'd runs on every line that does not match, so only maths lines remain.')
K.quiz('m', 'What does sed -i.bak \'s/a/b/\' f do?', ['Prints the change', 'Changes f and saves the original as f.bak', 'Creates f.bak only', 'Fails'], 1, 'In place with backup.', '-i with a suffix keeps a backup copy.')
K.quiz('h', 'Which command prints the number of lines in a file?', ["sed -n '$='", "sed '$d'", "sed -n '1p'", "sed '='"], 0, 'Line number of the last line.', "= prints the line number, $ selects the last line.")
K.quiz('h', 'With sed -E, which brackets capture part of a match so the replacement can reuse it?', ['( )', '[ ]', '{ }', '< >'], 0, 'Groups.', 'Round brackets capture a group, and a backslash with its number puts it back.')
K.quiz('h', 'A script written for GNU sed uses sed -i \'s/a/b/\' f. What happens on macOS?', ['It works the same', 'macOS sed takes the script as the backup suffix and fails or misbehaves, it needs sed -i \'\'', 'It deletes f', 'It asks for a password'], 1, 'BSD sed -i needs an argument.', 'On BSD and macOS the suffix argument of -i is required.')
K.quiz('x', 'What is the sed hold space?', ['A swap file', 'A second buffer that keeps text between cycles, used with h, H, g, G and x', 'The output file', 'The regex cache'], 1, 'Second buffer.', 'The hold space lets sed work across lines.')

K.calc('e', "A file has 50 lines. How many lines does sed '1d' print?", '49', 'One line fewer.', ['Lines: 50.', 'Deleted: 1.', eq('50 − 1 = 49')], check=49)
K.calc('e', "How many lines does sed -n '10,24p' print from a 100 line file?", '15', 'Count both ends.', ['From line 10 to line 24.', 'Count = 24 − 10 + 1.', eq('15 lines')], check=15)
K.calc('m', "The line 'banana' goes through sed 's/a/X/g'. How many X characters are in the result?", '3', 'Count the a letters.', ['banana has the letters b a n a n a.', 'Every a becomes X with g.', eq('3 X characters: bXnXnX')], check=3)
K.calc('m', "Same line, but sed 's/a/X/2'. Which position (1 to 6) holds the X?", '4', 'Only the second a.', ['The a letters are at positions 2, 4 and 6.', 'Flag 2 replaces only the second one.', eq('Position 4: banXna')], check=4)
K.calc('m', "A config has 120 lines, 35 of them comments starting with #, and 10 empty lines. How many lines does sed -e '/^#/d' -e '/^$/d' print?", '75', 'Remove both kinds.', ['Comment lines: 35.', 'Empty lines: 10.', eq('120 − 35 − 10 = 75 lines')], check=75)
K.calc('h', 'sed -i.bak runs on 300 files of 40 KB each. How many megabytes of backups appear (1 MB = 1000 KB)?', '12', 'One backup per file.', ['Backups: 300 files.', 'Each 40 KB: 300 × 40 = 12,000 KB.', eq('12,000 KB = 12 MB')], check=12)

K.must('Cycle', 'sed reads a line into the pattern space, runs the script, prints it (unless -n), and repeats. The file is not changed without -i.')
K.must('Substitute', 's/old/new/ first match, /g all, /2 the second, /I ignore case. & is the match. With -E, ( ) capture groups that a backslash and a number put back.')
K.must('Addresses', '3, $, /regex/, 2,5 and /a/,/b/ ranges, ! to invert. sed -n \'/x/p\' works like grep.')
K.must('Commands', 'd delete, p print, q quit, i a c insert, append, change, y translate, = line number. Give several with -e or separate them with a semicolon.')
K.must('In place', 'sed -i edits the file, sed -i.bak keeps a backup. macOS needs sed -i \'\'. Preview without -i first.')

T = K.topic(
    slug='sed', topic='sed',
    step=(2, 'Searching and editing text', 'lx-power-2', 'Find lines with grep and regular expressions, change text with sed, and turn columns into reports with awk.', 'Intermediate'),
    title='sed: the stream editor', short='sed', badge='2.2', minutes=45, added='2026-11-23',
    lead='Change text without opening an editor: find and replace with regular expressions, delete or print chosen lines, and safely edit files in place, line by line, as the text streams past.',
    desc='The sed cycle and pattern space, the s command with g, N, I and p flags, & and capture groups with -E, other delimiters, addresses, ranges and negation, d p q i a c y and =, -n, -i and -i.bak, the macOS difference, the hold space, and where sed came from.',
    summary='The sed cycle, s/old/new/g, addresses and ranges, d and p, -n, -E and -i.',
    keywords=['sed', 'stream editor', 'find and replace', 's///g', 'sed -i', 'sed -n', 'addresses', 'regex replace', 'delete lines'],
    recap='<p>sed runs a script on each line. s/old/new/g replaces, addresses choose lines, d deletes, -n with p prints chosen lines, and -i.bak edits the file with a backup.</p>')
