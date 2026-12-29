# Power tools 2.1: grep and regular expressions. grep options, basic and extended regular expressions, character
# classes, anchors, repetition, groups and alternation, -r -l -o -c -n -A -B -C. Sources: GNU grep manual (3.11),
# grep(1), regex(7), POSIX Base Definitions chapter 9 Regular Expressions, K. Thompson, "Regular Expression Search
# Algorithm", CACM 11(6), 1968, S. C. Kleene, "Representation of Events in Nerve Nets and Finite Automata", 1956,
# Mike Haertel's 2010 mailing list note "why GNU grep is fast".
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('grep', 'Finding lines: grep', f'''
<h3>The sieve in the sandpit</h3>
<p>A child has lost a small ring in the sandpit. The father does not take every grain of sand in his hand. He fetches a sieve. The sand falls through, and what remains is a stone, a bottle top, and the ring.</p>
<p><code>grep</code> is this sieve for text. You say what you are looking for, and of a file with a million lines the three remain in which it occurs. There is hardly a command that people who look after computers type more often.</p>
{cmdtable([
    ('grep word FILE', 'Lines that contain word (case sensitive)', 'grep ERROR app.log'),
    ('grep -i word', 'Ignore upper and lower case', 'grep -i error app.log'),
    ('grep -v word', 'Lines that do NOT contain word', 'grep -v INFO app.log'),
    ('grep -n word', 'Show line numbers', 'grep -n milk notes.txt'),
    ('grep -c word', 'Only count the matching lines', 'grep -c ERROR app.log'),
    ('grep -w word', 'Match whole words only', 'grep -w in poem.txt'),
    ('grep -o pattern', 'Print only the matched part', "grep -o '[0-9]*%' app.log"),
    ('grep -r word DIR', 'Search every file below DIR', 'grep -r TODO src'),
    ('grep -l word FILES', 'Only list the names of files that match', 'grep -l ERROR logs/*'),
    ('grep -A2 -B1 word', 'Also show 2 lines After and 1 line Before each match (-C for both)', 'grep -A2 ERROR app.log'),
    ('grep -e a -e b', 'Several patterns, a line matching any of them is printed', 'grep -e apple -e kiwi fruits.txt'),
    ('grep -q word', 'Print nothing, only set the exit status (0 found, 1 not found)', 'grep -q root /etc/passwd')])}
<p>The name looks like a noise and has a sober origin. In an old editor called <code>ed</code> the command for &ldquo;search everywhere for this pattern and print it&rdquo; was <code>g/re/p</code>: globally, regular expression, print. People needed it so often that a program of its own was made out of it.</p>
{run('grep on the server log', """grep ERROR logs/app.log
grep -c INFO logs/app.log
grep -v INFO logs/app.log
grep -n -i 'logged in' logs/app.log
grep -A1 WARN logs/app.log
grep -r ERROR logs
ls -l | grep '^d'""", note='With -r, grep puts the file name in front of each line. ls -l | grep ^d keeps only folders, because their lines start with d.')}
<p>The seven commands in this box are seven different questions to the same diary. Go through them.</p>
<p>The first: where does it say ERROR? Two lines. The second: how many INFO are there? With <code>-c</code> you get only the number. The third turns the sieve round. <code>-v</code> shows everything in which the word does not occur. This is wonderful with logs. You do not know what you are looking for, but you know what is normal. Take away everything normal, and look at what is left over.</p>
<p>The fourth adds the line number with <code>-n</code> and with <code>-i</code> does not care about capital letters. The fifth shows one more line after each hit, <code>-A1</code> for &ldquo;after&rdquo;. An error rarely comes alone, and the reason often stands in the line before it or after it. For &ldquo;before&rdquo; there is <code>-B</code>, for both <code>-C</code>.</p>
<p>The sixth searches a whole folder with everything in it. And the last one shows that the sieve can also stand at the end of a chain. <code>ls -l</code> gives out a list, and <code>grep '^d'</code> lets only the lines through that begin with d. These are the folders. The little roof in front of the d is the first sign of a secret language that is about to begin.</p>
<p>You can also turn the question round completely and ask not for the lines but for the files. <code>grep -l</code> gives only the names of the files in which something was found. In a folder with three hundred recipes <code>grep -l cinnamon *</code> is the question &ldquo;in which recipes is there cinnamon&rdquo;, and the answer is a list of file names that you can pass on to the next command. With <code>-L</code> you get the opposite, the files in which it does not occur. This one is astonishingly useful: which of our forty contracts does not contain the word &ldquo;notice period&rdquo; at all.</p>
<p>A second small friend is <code>-w</code>, for word. If you look for <code>cat</code>, you also find concatenate, vacation and scatter. With <code>-w</code> the word has to stand on its own.</p>
{note('Put the pattern in single quotes. Then the shell leaves * ? $ and spaces alone and grep receives exactly what you typed.', 'tip')}
''', kw=['grep', 'grep -i', 'grep -v', 'grep -c', 'grep -n', 'grep -r', 'grep -l', 'grep -o', 'grep -A', 'grep -q', 'g/re/p'])

K.lesson('basic', 'Regular expressions: the basic building blocks', f'''
<h3>A description of the missing cat</h3>
<p>On a lamp post hangs a note: &ldquo;Cat missing. Black, with one white paw, collar red or blue, name on it unreadable, but it begins with M.&rdquo; Nobody has a photograph. And still everybody who sees the cat will recognise it. The note does not describe one picture. It describes everything that comes into question.</p>
<p>A regular expression, or regex for short, is such a description for text. You do not say &ldquo;order 1042&rdquo;. You say: &ldquo;the word order, then a space, then some digits&rdquo;. With this you find order 1042 and also all the others whose numbers you do not know.</p>
<p>Most characters in it simply stand for themselves. A few have a special meaning, and you can start with these.</p>
{fxs(fx('.', 'any one character', 'h.t matches hat, hot and h9t.', key=True),
     fx('*', 'the item before, 0 or more times', 'lo*l matches ll, lol and loooool.'),
     fx('^ and $', 'start and end of the line', '^ERROR matches lines that begin with ERROR. ^$ matches empty lines.', key=True),
     fx('[abc] [a-z] [^0-9]', 'one character from a set', '[aeiou] any vowel. [^0-9] any character that is not a digit.'),
     fx('[[:digit:]] [[:alpha:]] [[:space:]]', 'named classes', 'Work the same in every language setting.'),
     fx('backslash', 'make a special character plain', 'A backslash before a dot makes it a real dot, so the pattern 1 backslash dot 5 matches 1.5 but not 125.'))}
<p>Learn them in three groups. The first tells you where: <code>^</code> is the beginning of the line, <code>$</code> is the end. The second tells you what: the dot is any character whatsoever, and the square brackets are one from a selection. The third tells you how often: the star means as often as you like, including not at all.</p>
{play('lx-regex')}
<p>The animation reads a pattern to you piece by piece and then tries it out on every line. Type <code>^A</code> first, then <code>a$</code>. Then a pattern with a dot. Before each step decide yourself which lines will remain. If you are wrong, do not look at the result but at the piece that you read wrongly.</p>
{run('Anchors, dots and sets', """grep '^Asha' marks.csv
grep 'a$' fruits.txt
grep 'gr.nd' notes.txt
grep '^[A-Z]' marks.csv | head -n 2
grep '[0-9][0-9]%' logs/app.log
grep -c '^$' poem.txt
grep -o '[[:digit:]]*s$' logs/app.log""", note='^$ counts empty lines (there are none in poem.txt). The last command prints only the "30s" at the end of the timeout line.')}
<p><code>'^Asha'</code> finds Asha only at the beginning of the line. <code>'a$'</code> finds the fruit that ends in a, and that is the banana. <code>'gr.nd'</code> lets any character be in the middle. <code>'[0-9][0-9]%'</code> is the description of a two digit percentage, and it finds the disk that is 81 per cent full, without anybody having known the number. And <code>'^$'</code> is particularly pretty: beginning, and directly after it the end. So there is nothing in between. This is an empty line.</p>
<h3>Reading a pattern like a sentence</h3>
<p>Many people see something like <code>^[0-9][0-9]*,.*ERROR$</code> and turn the page. Try it like this instead. Cover everything with a sheet of paper and move it to the right piece by piece, and say each piece in words.</p>
<p><code>^</code> &ldquo;At the beginning of the line&rdquo;. <code>[0-9]</code> &ldquo;stands a digit&rdquo;. <code>[0-9]*</code> &ldquo;and then perhaps more digits&rdquo;. <code>,</code> &ldquo;then a comma&rdquo;. <code>.*</code> &ldquo;then anything at all&rdquo;. <code>ERROR</code> &ldquo;then the word ERROR&rdquo;. <code>$</code> &ldquo;and after that the line is finished.&rdquo;</p>
<p>All together: a line that begins with a number, then has a comma, and ends in ERROR. You have not needed any cleverness for this, only patience. Reading a regex is not a talent. It is reading very small print slowly. Writing works in the same way, in the other direction. First say the sentence in words, and only then translate it, piece by piece.</p>
<p>There is one thing that you should know about brackets. <code>[abc]</code> is one character, namely a or b or c, and not the word abc. <code>[a-z]</code> is one small letter. And a little roof as the first thing inside the brackets turns them round: <code>[^0-9]</code> is one character that is not a digit. So the roof has two meanings, outside &ldquo;beginning of the line&rdquo; and inside &ldquo;not&rdquo;. Nobody finds that beautiful, and everybody gets used to it.</p>
<p>For the most common groups there are also names, such as <code>[[:digit:]]</code> for a digit and <code>[[:space:]]</code> for a space or a tab character. They look clumsy with their double brackets, but they also work with languages whose alphabet has more letters than the English one.</p>
{note('A regex star is not the shell star. In a file pattern *.txt means "anything". In a regex * means "repeat the item before it", so .* is the regex for "anything".', 'warn')}
<p>This note prevents the most common confusion of the first months. In file names the star stands by itself for anything at all. In a regex it stands for nothing by itself. It says something about its neighbour on the left: repeat it. So &ldquo;anything at all&rdquo; is written <code>.*</code> there, a dot for any character, and a star for as often as you like. Two languages use the same character. As the word &ldquo;gift&rdquo; is a present in English and poison in German, you have to know in which country you are.</p>
''', kw=['regular expression', 'regex', '.', '*', '^', '$', '[a-z]', '[^0-9]', 'character class', '[[:digit:]]', 'escape', 'Kleene'])

K.lesson('extended', 'Extended regular expressions: grep -E', f'''
<h3>The form with more boxes</h3>
<p>With <code>grep -E</code> a few more characters come into play, and the patterns become shorter and more readable. The E stands for extended.</p>
{table(['Extended (grep -E)', 'Basic (grep)', 'Meaning', 'Example'], [
    ['<code>+</code>', '<code>\\+</code>', 'the item before, 1 or more times', '<code>[0-9]+</code> one or more digits'],
    ['<code>?</code>', '<code>\\?</code>', 'the item before is optional', '<code>colou?r</code> matches color and colour'],
    ['<code>{3}</code> <code>{2,4}</code>', '<code>\\{3\\}</code>', 'exact number or range of repeats', '<code>[0-9]{4}</code> four digits, a year'],
    ['<code>a|b</code>', '<code>a\\|b</code>', 'a or b', '<code>ERROR|WARN</code>'],
    ['<code>( )</code>', '<code>\\( \\)</code>', 'group items together', '<code>(ab)+</code> matches ab, abab'],
    ['<code>\\b</code>, <code>\\&lt;</code>, <code>\\&gt;</code>', 'same', 'word boundary, start or end of a word', '<code>\\bcat\\b</code>']])}
<p>These four are worth the effort. <code>+</code> means at least once. <code>?</code> means once or not at all. <code>{{2}}</code> means exactly twice. And the vertical line <code>|</code> means &ldquo;or&rdquo;. With round brackets you hold together what belongs together.</p>
{run('Extended patterns at work', """grep -E 'ERROR|WARN' logs/app.log
grep -E '^(Asha|Ravi),' marks.csv
grep -E ',[89][0-9]$' marks.csv
grep -Eo '[0-9]{2}:[0-9]{2}:[0-9]{2}' logs/app.log | head -n 3
grep -Eo 'order [0-9]+' logs/app.log
grep 'ERROR\\|WARN' logs/app.log | wc -l""", note='The last line uses basic syntax, where the | needs a backslash. ,[89][0-9]$ finds marks from 80 to 99 at the end of each line.')}
<p>Read the third command slowly, because it is a small masterpiece. <code>,[89][0-9]$</code>. A comma. Then an 8 or a 9. Then any digit. Then the end of the line. So it finds the marks from 80 to 99, and grep cannot calculate at all. It knows nothing of &ldquo;greater than 80&rdquo;. It only knows what numbers from 80 to 99 look like.</p>
<p>This also shows the limit. If a pupil had 100, she would not be found, because 100 looks different: three digits, a 1 at the front. Someone who describes numbers by their appearance has to think of all the appearances. If you really want to calculate, take <code>awk</code>, and that comes in the next but one chapter.</p>
<p>In the fourth command there are two new things. <code>{{2}}</code> says two digits, a colon, two digits, a colon, two digits: that is a time of day. And <code>-o</code> shows only what fits, and not the whole line. In this way the sieve becomes a pair of tweezers. You no longer pull the line out of the log, but the time of day out of the line.</p>
<p>In plain <code>grep</code>, without <code>-E</code>, the same possibilities exist, but they need a backslash in front: <code>\\+</code>, <code>\\?</code>, <code>\\|</code>. That is historical and a nuisance. Get into the habit of always writing <code>-E</code> when you use more than the simplest patterns.</p>
{deep('Greedy matching and grep -P', '<p>Repetition is <b>greedy</b>: <code>a.*b</code> on "a1b2b" matches the whole "a1b2b", not just "a1b". GNU grep also offers <code>grep -P</code> for Perl compatible expressions with extras such as <code>\\d</code> for a digit, lazy repeats like <code>.*?</code> and look ahead. It is very common in scripts written by Python and JavaScript programmers, but it is not part of POSIX and may be missing on other systems.</p>')}
{lab('Hunt through the log', [
    ('Show every ERROR line of <code>logs/app.log</code>.', 'grep ERROR logs/app.log', [{'cmd': r'grep'}, {'out': '^2026-11-23 09:02:40 ERROR payment failed for order 1042\\n2026-11-23 09:04:18 ERROR database timeout after 30s$'}]),
    ('Count the INFO lines with one option.', 'grep -c INFO logs/app.log', [{'cmd': r'grep\s+-c'}, {'out': '^4$'}]),
    ('Show all lines that are NOT INFO.', 'grep -v INFO logs/app.log', [{'cmd': r'grep\s+-v'}, {'out': 'WARN'}]),
    ('Find lines with ERROR or WARN in one extended pattern.', "grep -E 'ERROR|WARN' logs/app.log", [{'cmd': r'grep\s+(-E|-iE|-Ei)'}, {'out': 'WARN'}, {'out': 'database timeout'}]),
    ('Show the WARN line plus the one line after it.', 'grep -A1 WARN logs/app.log', [{'cmd': r'-A\s*1|-C\s*1'}, {'out': 'payment failed'}]),
    ('Print only the order number part (like <code>order 1042</code>) with grep -o.', "grep -Eo 'order [0-9]+' logs/app.log", [{'cmd': r'-[A-Za-z]*o'}, {'out': '^order 1042$'}]),
    ('List the names of students whose mark is 80 or more, from <code>marks.csv</code>.', "grep -E ',[89][0-9]$' marks.csv | cut -d, -f1", [{'cmd': r'grep'}, {'out': '^Asha\\nMeera\\nAsha$'}]),
    ('Search the whole <code>logs</code> folder for the word timeout.', 'grep -r timeout logs', [{'cmd': r'grep\s+-[a-zA-Z]*r'}, {'out': 'logs/app.log:'}])])}
<h3>Brackets that remember</h3>
<p>Round brackets have a second task besides holding together. They remember what they have found, and with <code>\\1</code> you can demand the same thing again. <code>grep -E '\\b([a-z]+) \\1\\b'</code> finds places at which the same word stands twice in a row, &ldquo;the the&rdquo; for instance. This is the typing error that spelling checkers used to miss and that the eye always reads over. Try it on a long text of your own. There is nearly always one in it.</p>
<p>Here grep leaves its simple way of working, because it has to remember something, and becomes slower. With normal files you will not notice it. But it is good to know that this one ability has a price, and the last lesson explains why.</p>
<h3>A second example: the wrong telephone numbers</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A riding school in Leeuwarden has a list with 640 parents. When a storm comes, they are supposed to receive a message on their phones, and with 23 of them nothing arrives. Sietske suspects that the numbers were typed in wrongly, but she does not want to read 640 lines.</p>
<p>She thinks about what a correct number looks like. In her list: a plus sign, then 31, then a 6, then eight digits, and after that nothing more. As a pattern: <code>^\\+316[0-9]{{8}}$</code>. The backslash in front of the plus sign says that she means a real plus here and not &ldquo;at least once&rdquo;.</p>
<p>And now comes the decisive idea. She does not look for the correct ones but for the others: <code>grep -Ev '^\\+316[0-9]{{8}}$' numbers.txt</code>. The <code>v</code> turns the sieve round. 23 lines remain. In eleven of them a digit is missing. In seven there are spaces. In four it says 0031 at the front. And one contains the sentence &ldquo;ask her sister&rdquo;.</p>
<p>Whoever describes what is right automatically finds everything that is wrong, including what they would never have thought of. Nobody would have searched for &ldquo;ask her sister&rdquo;.</p>
''', kw=['grep -E', 'extended regex', '+', '?', '{n,m}', 'alternation', '|', 'group', 'word boundary', 'greedy', 'grep -P'])

K.lesson('levels', 'grep and regex from school to research', f'''
<h3>How the machine reads a description</h3>
<p>Inside, grep turns your pattern into a small map with stations. At each character of the text it moves on one station, or it falls back. If it reaches the last station, the line is a hit. The nice thing about it is that it looks at each character once. The time therefore depends on the length of the text and not on how complicated the pattern is.</p>
<p>Other programs do it differently. They try out one way, and if it does not lead to the goal, they go back and try the next. This allows more artful patterns. But with an unlucky one the number of ways grows so quickly that a computer calculates for hours over a line with thirty characters. The following story is about that.</p>
{ladder(
    '<p>grep finds lines that contain a pattern. A dot means any character, a star means repeat, ^ is the start of the line and $ the end. grep -E adds + ? | and braces for counts.</p>',
    '<p>POSIX defines basic (BRE) and extended (ERE) regular expressions. grep selects lines matching any of its patterns, with options for inversion, counting, context and recursion. Matching uses leftmost longest semantics for ERE in POSIX, while Perl style engines use leftmost first with backtracking.</p>',
    '<p>Regular expressions without back references describe regular languages and can be matched by finite automata in time linear in the input. Thompson built an NFA in 1968. GNU grep compiles patterns to a DFA, skips quickly to candidate lines with a Boyer and Moore style search for fixed strings, and avoids splitting input into lines until a match is found. Back references (<code>\\1</code>) are not regular and force a slower backtracking matcher.</p>',
    '<p>Backtracking engines can take exponential time on patterns like (a+)+$, which caused real outages, for example the Stack Overflow outage of July 2016 and a Cloudflare outage in July 2019 (ReDoS, regular expression denial of service). Research and modern engines such as RE2 and Rust regex guarantee linear time, and tools such as ripgrep combine them with SIMD string search and parallel directory walking.</p>')}
{scene('the 2019 regex outage', '<p>On 2 July 2019 a single new firewall rule containing the regex fragment <code>.*(?:.*=.*)</code> made CPUs on Cloudflare servers worldwide hit 100 percent, and sites behind it returned errors for about 27 minutes. The pattern caused heavy backtracking. Cloudflare later moved its rules to engines that guarantee linear time. Simple patterns and engines like GNU grep or RE2 avoid this class of bug.</p>')}
<h3>The same language everywhere</h3>
<p>The effort is worth it for one more reason. This language does not belong to grep. You will meet the same signs in <code>sed</code> and <code>awk</code> in the next two chapters, in <code>less</code> when you search with <code>/</code>, in every programming language, in most editors under &ldquo;search and replace&rdquo;, and in many tables on the internet that have a filter. The roof, the dollar, the dot, the star and the square brackets mean the same everywhere. Only at the edges are there dialects: <code>\\d</code> for a digit is understood by Python and JavaScript and also by <code>grep -P</code>, but not by plain grep.</p>
<p>It is like learning to read music. It takes a few unpleasant evenings, and then you can do it on any instrument.</p>
<h3>A wrong belief: a longer pattern is a better pattern</h3>
<p>On the internet there are patterns for mail addresses that are half a page long. Hardly anybody can read them, and they still let wrong addresses through and refuse correct ones. The purpose of a pattern is seldom perfection. It is to get from a million lines to twenty that a human being can look at. Begin with the simplest one that comes to your mind, look at what comes out, and make it more precise only when something gets in the way. If you do not understand your own pattern three days later, it was too clever.</p>
<p>One more practical piece of advice. If you want to search for a fixed text in which special characters occur, such as <code>price (old) *</code>, then take <code>grep -F</code>. The F stands for fixed. Then no character has a special meaning any more, and you do not have to think about it at all.</p>
<h3>What you should take with you</h3>
<ul><li><code>grep</code> lets those lines through in which something occurs. <code>-v</code> turns it round, <code>-c</code> counts, <code>-i</code> ignores capitals, <code>-n</code> numbers, <code>-r</code> searches whole folders.</li><li>Patterns belong in single quotation marks, so that the shell does not touch them.</li><li><code>^</code> beginning, <code>$</code> end, <code>.</code> any character, <code>[ ]</code> one from a selection, <code>*</code> repeat the neighbour on the left.</li><li>With <code>-E</code> you also get <code>+</code>, <code>?</code>, <code>{{ }}</code>, <code>|</code> and brackets. With <code>-o</code> you get only the part that fits.</li><li>To find mistakes, describe what is right and let the rest be shown to you with <code>-v</code>.</li></ul>
<p>Something for today: look for all the lines in <code>logs/app.log</code> that contain a number with at least three digits, and then show only these numbers. After that write down in words what you did, in the style of the note about the cat. If somebody else could build the pattern from your words, you have the language under control.</p>
''', kw=['BRE', 'ERE', 'finite automaton', 'DFA', 'NFA', 'Boyer Moore', 'backtracking', 'ReDoS', 'RE2', 'ripgrep', 'back reference'])

K.quiz('e', 'What does grep ERROR app.log print?', ['The number of errors', 'Every line of app.log containing ERROR', 'The first error only', 'The file name'], 1, 'Lines that match.', 'grep prints each matching line.')
K.quiz('e', 'Which option makes grep ignore upper and lower case?', ['-v', '-i', '-c', '-n'], 1, 'Ignore case.', '-i ignores case.')
K.quiz('e', 'Which option shows the lines that do NOT match?', ['-v', '-x', '-o', '-l'], 0, 'Invert.', '-v inverts the match.')
K.quiz('e', 'In a regex, what does ^ at the start mean?', ['Any character', 'The start of the line', 'Repeat', 'Not'], 1, 'Anchor.', '^ anchors the match to the start of the line.')
K.quiz('m', 'Which regex matches any single character?', ['*', '.', '?', '$'], 1, 'Dot.', 'A dot matches exactly one character.')
K.quiz('m', 'Which pattern finds empty lines?', ['^$', '$^', '.*', '[ ]'], 0, 'Start right next to end.', '^$ means nothing between the start and the end.')
K.quiz('m', 'What does [^0-9] match?', ['A digit', 'Any one character that is not a digit', 'The start of a number', 'Nothing'], 1, 'A caret inside brackets.', 'Inside [ ], a leading ^ negates the set.')
K.quiz('m', 'Which command finds lines containing ERROR or WARN?', ["grep 'ERROR|WARN'", "grep -E 'ERROR|WARN'", "grep -v ERROR WARN", "grep ERROR,WARN"], 1, 'Extended syntax.', 'In ERE the bar means or. Basic grep needs a backslash before the bar.')
K.quiz('m', 'How do you count how many lines contain "timeout"?', ['grep -n timeout', 'grep -c timeout', 'grep -l timeout', 'grep -o timeout'], 1, 'Count.', '-c prints the number of matching lines.')
K.quiz('h', 'Which regex matches colour and color?', ['colou*r', 'colou?r', 'colo.r', 'col(ou)r'], 1, 'Optional u.', '? makes the u optional (ERE).')
K.quiz('h', 'grep -E \'[0-9]{4}-[0-9]{2}\' matches which?', ['2026-11', '26-11', '2026/11', '202-611'], 0, 'Four digits, dash, two digits.', '{4} repeats the digit class exactly four times.')
K.quiz('h', 'What is the regex for "anything at all" (any text)?', ['*', '.*', '?', '[*]'], 1, 'Any character, repeated.', '. any character, * repeated zero or more times.')
K.quiz('x', 'Why can some regex engines hang on patterns like (a+)+$, while GNU grep does not?', ['GNU grep is newer', 'Backtracking engines may try exponentially many paths, automaton based matchers are linear', 'Because of -E', 'Because of UTF-8'], 1, 'Automata versus backtracking.', 'DFA style matching reads each character once.')

K.calc('e', 'logs/app.log has 7 lines and 4 contain INFO. How many lines does grep -v INFO print?', '3', 'The rest.', ['Total: 7.', 'Matching INFO: 4.', eq('7 − 4 = 3')], check=3)
K.calc('e', 'How many lines of fruits.txt (mango, apple, banana, apple, cherry, mango, apple, kiwi) does grep apple print?', '3', 'Count the apples.', ['apple appears on lines 2, 4 and 7.', 'Each match is one line.', eq('3 lines')], check=3)
K.calc('m', 'How many different strings does [0-9]{3} match?', '1000', 'Ten choices, three times.', ['Each position: 10 digits.', 'Three positions.', eq('10³ = 1000 strings')], check=1000)
K.calc('m', 'How many different strings does [ab][cd]? match?', '6', 'The second part is optional.', ['Without the optional part: 2 (a, b).', 'With it: 2 × 2 = 4.', eq('2 + 4 = 6 strings')], check=6)
K.calc('m', 'grep -A2 ERROR on a log where 2 errors are 10 lines apart. How many lines are printed in total (no separator lines counted)?', '6', 'Each match plus two after.', ['Per match: 1 + 2 = 3 lines.', 'The groups do not overlap.', eq('2 × 3 = 6 lines')], check=6)
K.calc('h', 'A backtracking engine tries 2ⁿ paths for a bad pattern on n characters. With 1 million paths per second, about how many seconds for n = 30 (2³⁰ ≈ 1.07 billion)?', '1074', 'Paths divided by speed.', ['Paths: 2³⁰ ≈ 1,073,741,824.', 'Speed: 1,000,000 per second.', eq('≈ 1074 seconds, almost 18 minutes')], check=1074)

K.must('grep', 'grep PATTERN FILE prints matching lines. -i case, -v invert, -c count, -n numbers, -w words, -o only the match.')
K.must('Searching wider', '-r searches folders, -l lists file names, -A -B -C add context, -q only sets the exit status.')
K.must('Basic regex', '. any char, * repeat, ^ start, $ end, [abc] set, [^abc] not in set, a backslash makes a special character plain. Quote patterns.')
K.must('Extended regex', 'grep -E: + one or more, ? optional, {n,m} counts, | or, ( ) groups. Basic grep needs backslashes.')
K.must('Regex is not glob', 'The shell * means anything, the regex * means repeat. .* is "anything" in a regex.')

T = K.topic(
    slug='grep-regex', topic='grep-regex',
    step=(2, 'Searching and editing text', 'lx-power-2', 'Find lines with grep and regular expressions, change text with sed, and turn columns into reports with awk.', 'Intermediate'),
    title='grep and regular expressions', short='grep and regex', badge='2.1', minutes=45, added='2026-11-23',
    lead='Find exactly the lines you need in files and pipelines with grep, and learn to read and write regular expressions, from a single dot to extended patterns with groups and counts.',
    desc='grep and its main options (-i -v -c -n -w -o -r -l -A -B -C -e -q), basic regular expressions (. * ^ $ sets and classes), extended syntax with grep -E (+ ? {} | ()), greedy matching, grep -P, regex versus shell globs, and how grep matches with automata.',
    summary='grep options, basic and extended regular expressions, anchors, sets, repeats and groups.',
    keywords=['grep', 'regex', 'regular expression', 'grep -E', 'grep -r', 'grep -v', 'anchors', 'character class', 'search text', 'log search'],
    recap='<p>grep prints matching lines, with -i -v -c -n -r -o and context options. Regex: . * ^ $ [ ], and with -E also + ? {} | ( ). Quote patterns and read them piece by piece.</p>')
