# Shell scripting 3.2: arrays and command-line options. Indexed arrays (create, read, length, indexes, append, unset,
# slices, negative indexes, "${a[@]}" versus "${a[*]}"), associative arrays with declare -A, filling arrays with
# globs, mapfile and read -a, per-element expansion, passing arrays to functions, getopts with OPTARG, OPTIND and a
# leading colon, long options with while and case, and the usage function. Sources: bash(1) sections Arrays,
# Parameter Expansion, SHELL BUILTIN COMMANDS (declare, mapfile, read, getopts, unset), POSIX getopts, the GNU Bash
# Reference Manual 6.7 and 4.2.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('indexed', 'Indexed arrays: many values under one name', f'''
<h3>The egg box</h3>
<p>You buy ten eggs. Nobody would carry them home loose in a bag. They come in a box with ten hollows, each egg in its own. You can take out the third without touching the others. You can see that one hollow is empty. And you can carry the whole box with one hand.</p>
<p>A simple variable is the bag. You can put three names into it, <code>files="a.txt b.txt c.txt"</code>, and take it apart at the spaces later. This works until a file is called <code>my holiday.txt</code>. Then an egg is broken.</p>
<p>An array is the box. Each value lies in a hollow of its own, no matter what is in it, spaces, stars or nothing at all. The hollows are numbered, and the count begins at zero.</p>
{cmdtable([
    ('a=(x "y z" w)', 'Create an array with three elements', 'colours=(red "dark green" blue)'),
    ('${a[i]}', 'One element (index from 0, negative counts from the end)', 'echo "${colours[-1]}"'),
    ('"${a[@]}"', 'All elements, each as its own word', 'for c in "${colours[@]}"; do ...'),
    ('${#a[@]}', 'Number of elements', 'echo ${#colours[@]}'),
    ('${!a[@]}', 'The indexes that exist', 'echo ${!colours[@]}'),
    ('a+=(v)', 'Append one or more elements', 'colours+=(pink)'),
    ('a[i]=v', 'Set one element', 'colours[0]=crimson'),
    ('unset "a[i]"', 'Remove one element (the others keep their index)', 'unset "colours[1]"'),
    ('"${a[@]:s:n}"', 'A slice: n elements from index s', 'echo "${colours[@]:1:2}"')])}
{play('lx-array')}
<p>In the animation you see the hollows and their numbers. Add something at the end. Then take one out of the middle and pay attention to the numbers of the others: they do not move up. The hollow is empty, and that is all. This surprises everyone who comes from another language.</p>
{run('Indexed arrays, run for real', """colours=(red "dark green" blue)
echo "count: ${#colours[@]}, first: ${colours[0]}, last: ${colours[-1]}"
for c in "${colours[@]}"; do echo "[$c]"; done
for c in ${colours[@]}; do echo "<$c>"; done
colours+=(pink)
colours[9]=black
echo "indexes: ${!colours[@]}"
unset "colours[1]"
echo "after unset: ${#colours[@]} elements, indexes ${!colours[@]}"
echo "slice: ${colours[@]:1:2}"
packed=("${colours[@]}")
echo "packed indexes: ${!packed[@]}"
declare -p packed""", note='Quoted "${colours[@]}" kept dark green as one item, the unquoted form split it. Index 9 was allowed even though 4 to 8 do not exist. After unset the other indexes stayed where they were. Copying into a new array packed the values into 0, 1, 2 and 3. declare -p prints an array in a form you could paste back into bash.')}
<p>Go through the two loops. With <code>"${{colours[@]}}"</code>, in quotation marks, there are three: red, dark green, blue. Without them there are four, because dark green was cut into two. It is the same rule as always, and here it matters twice as much. The whole purpose of the box was that nothing falls apart. Without the quotation marks you empty the box into the bag at the end.</p>
<p>Then comes <code>colours[9]=black</code>, although there were only four. That is allowed. Now there is something at 0, 1, 2, 3 and 9, and nothing in between. <code>${{#colours[@]}}</code> says how many eggs there are, and not what the highest number is. If you count from 0 to the number, you miss the last one and find empty ones on the way. So always go through the values themselves with <code>"${{a[@]}}"</code> or through the existing numbers with <code>"${{!a[@]}}"</code>.</p>
<p>If you want to close the gaps, copy the whole thing once: <code>packed=("${{colours[@]}}")</code>. The eggs are put into a new box, one after another.</p>
{note('${#a[@]} counts elements, it is not the highest index plus one. Loop over "${a[@]}" for values or over "${!a[@]}" for indexes, never from 0 to the length minus 1, because arrays can have gaps.', 'warn')}
<p>A word about the curly brackets, since they are often forgotten. <code>echo $colours[1]</code> does not print the second colour. It prints the first, followed by the text <code>[1]</code>. Without the curly brackets the shell sees only <code>$colours</code> and takes the square ones for ordinary characters. And <code>$colours</code> on its own means hollow number zero. So with arrays there is no short form. It is always <code>${{colours[1]}}</code>, with everything that belongs to it.</p>
<h3>What it is most often used for</h3>
<p>There is one use that is worth more than all the others: putting a command together. Suppose your script is supposed to call <code>rsync</code>, sometimes with <code>--dry-run</code> and sometimes not, and with an exclusion if one was given. With a text you would get into trouble with quotation marks inside quotation marks. With an array it is easy. <code>args=(-a --delete)</code>. If it is a rehearsal, <code>args+=(--dry-run)</code>. If there is an exclusion, <code>args+=(--exclude "$pattern")</code>. And at the end <code>rsync "${{args[@]}}" "$from" "$to"</code>. Each piece arrives exactly as you put it in. Remember this pattern. It replaces a whole family of tricks with <code>eval</code>, and <code>eval</code> is one of the most dangerous words in the shell.</p>
''', kw=['array', 'indexed array', 'array index', '"${a[@]}"', '${#a[@]}', '${!a[@]}', 'append to array', 'unset element', 'array slice', 'negative index', 'sparse array', 'declare -p'])

K.lesson('assoc', 'Associative arrays: values looked up by name', f'''
<h3>Lockers with names</h3>
<p>In the changing room of a swimming club the lockers do not have numbers but names. If you are looking for Meera&rsquo;s things, you do not go to locker 14, you go to the one that says Meera. Nobody has to know in which place it is.</p>
<p>An associative array is this row of lockers. Instead of a number there is any text you like on the door. You already know it from awk, where it was a cupboard with drawers. bash has it too, but wants to be told beforehand: <code>declare -A</code>.</p>
{run('A phone book and a word counter', """declare -A phone=([asha]=98450 [ravi]=99001)
phone[meera]=97300
echo "Ravi: ${phone[ravi]}"
echo "${#phone[@]} entries"
for name in "${!phone[@]}"; do echo "$name -> ${phone[$name]}"; done | sort
[[ -v phone[john] ]] || echo "no number for john"
unset "phone[asha]"
echo "keys now: $(printf '%s\\n' "${!phone[@]}" | sort | tr '\\n' ' ')"
declare -A count=()
while read -r fruit; do (( count[$fruit]++ )); done < fruits.txt
for f in "${!count[@]}"; do echo "${count[$f]} $f"; done | sort -rn""", note='Keys can be any text. The loop over keys was piped into sort because bash returns keys in its own order. [[ -v ]] tests whether a key exists. (( count[$fruit]++ )) counts every word, starting from nothing, which is the classic way to tally items in bash.')}
<p>The first half is a small telephone book. Put in, look up, count, go through all, ask whether somebody is there, take out. That is everything that one does with such a thing, and in this order you can use it as a template.</p>
<p><code>[[ -v phone[john] ]]</code> asks whether there is a locker with this name at all. That is something different from asking whether something is in it. A locker can exist and be empty. If you only look at the content, you cannot tell the two apart.</p>
<p>The second half counts. <code>(( count[$fruit]++ ))</code>: go to the locker with the name of this fruit and add one. If there is none, there is one now. In four lines the shell has done what <code>sort | uniq -c</code> does. For counting alone take that. For counting while you are doing something else in the same loop, take this one.</p>
{note('Without declare -A, phone[asha]=1 creates an indexed array, and the text asha is read as arithmetic, which gives index 0. Every key then overwrites the same element.', 'warn')}
<p>This note describes a really nasty mistake, because there is no error message. If you forget <code>declare -A</code>, bash takes the name on the door for a sum. What is <code>asha</code>? A variable that does not exist, so zero. <code>ravi</code>? Zero too. All three telephone numbers land one after another in locker 0, and at the end only the last one is left. If your associative array always contains exactly one entry, no matter how much you put in, then this is the reason.</p>
''', kw=['associative array', 'declare -A', 'dictionary', 'hash map', 'keys', '${!a[@]}', '-v key exists', 'word count', 'count items', 'key order'])

K.lesson('fill', 'Filling, joining and passing arrays', f'''
<h3>Filling the box</h3>
<p>You will seldom type an array out by hand. It is filled: from a file, from the output of a command, from a line that you cut up.</p>
{cmdtable([
    ('files=(*.log)', 'Fill from a glob (add shopt -s nullglob for none)', 'logs=(/var/log/*.log)'),
    ('mapfile -t lines < file', 'One element per line (-t removes the newline). readarray is the same', 'mapfile -t hosts < hosts.txt'),
    ('read -ra parts <<< "$s"', 'Split one line into words', 'IFS=, read -ra f <<< "$row"'),
    ('"${a[*]}"', 'All elements joined with the first character of IFS', '(IFS=,; echo "${a[*]}")'),
    ('"${a[@]/old/new}"', 'Change every element, also # % ^^ and ,,', 'echo "${files[@]%.log}"'),
    ('fn "${a[@]}"', 'Pass an array to a function as its arguments', 'sum "${nums[@]}"')])}
{run('Arrays from files, commands and functions', """mapfile -t lines < poem.txt
echo "${#lines[@]} lines, line 2 is: ${lines[1]}"
row="Asha,maths,91"
IFS=, read -ra field <<< "$row"
echo "name=${field[0]} score=${field[2]}"
txt=(*.txt)
echo "${#txt[@]} text files: ${txt[*]}"
echo "without extension: ${txt[@]%.txt}"
nums=(4 8 15 16 23 42)
joined=$(IFS=+; echo "${nums[*]}")
echo "$joined = $(( $joined ))"
sum() { local t=0 n; for n in "$@"; do (( t += n )); done; echo "$t"; }
echo "sum: $(sum "${nums[@]}")"
mapfile -t sorted < <(printf '%s\\n' "${nums[@]}" | sort -rn)
echo "largest first: ${sorted[*]}"
words=($(echo "one two  three"))
echo "${#words[@]} words\"""", note='mapfile read the poem into one element per line. read -ra split the CSV row at commas. With IFS set to a plus sign inside the $( ) subshell, "${nums[*]}" became 4+8+15+16+23+42, and $(( )) added it up. The script’s own IFS was not touched. A function receives an array as its normal arguments. Sorting goes through printf, sort and mapfile.')}
<p><code>mapfile -t lines &lt; poem.txt</code> is the most convenient way to read a whole file. One line in each hollow. The <code>-t</code> takes away the line breaks at the end, and you nearly always want that. With files of a few thousand lines this is quicker than a loop with read. With a file of many gigabytes it is a bad idea, because everything has to fit in the memory at once.</p>
<p><code>IFS=, read -ra field &lt;&lt;&lt; "$row"</code> cuts a line at the commas. Because the <code>IFS=,</code> stands directly in front of read, it applies only there.</p>
<p><code>txt=(*.txt)</code> takes the file names from the shell. No ls, no cutting up, and every name in one piece.</p>
<p>Then the opposite direction, out of the box and into a text. <code>"${{a[*]}}"</code> with a star glues all of them together, with the first character of IFS in between. In the example this makes <code>4+8+15+16+23+42</code>, and <code>$(( ))</code> calculates it straight away. Notice the brackets round it: the changed IFS lives only in the child and does no damage outside.</p>
<p>So there are two forms with a tiny difference. <code>"${{a[@]}}"</code> gives you all the eggs, each on its own. <code>"${{a[*]}}"</code> gives you an omelette. In nine cases out of ten you want the eggs.</p>
<p>At the end you see an example of how not to do it: <code>words=($(echo "one two three"))</code>. It works here, because there is nothing dangerous in it. As soon as there is a star in the text, the shell turns it into file names. For the output of commands take <code>mapfile -t words &lt; &lt;(command)</code>.</p>
<h3>Changing everything at once</h3>
<p>What you learned in the chapter on expansions about cutting and replacing also works on a whole box. <code>"${{txt[@]%.txt}}"</code> takes the ending away from every element. <code>"${{files[@]/#//backup/}}"</code> would put a folder in front of every one. No loop is needed for it, and it is over in an instant. In the box above you can see it in the line &ldquo;without extension&rdquo;.</p>
<p>And sorting? For this bash has nothing of its own. You let the elements out, one per line, send them through <code>sort</code>, and collect them again with mapfile. In the example that is the line with <code>sorted</code>. It reads backwards at first: <code>mapfile -t sorted &lt; &lt;(printf '%s\\n' "${{nums[@]}}" | sort -rn)</code>. Begin on the inside. printf writes each number on a line of its own. sort puts them in order. mapfile fills the new box. Three tools that you already know, in one line.</p>
<h3>Handing over a whole box</h3>
<p>If you want to give an array to a function, you hand over the eggs one after another, <code>sum "${{nums[@]}}"</code>, and in there they are <code>"$@"</code>. The function counts how many have arrived. That is enough for almost everything. If you have to hand over two arrays, you get into difficulties, because nobody knows where the first one ends. There are ways of doing it, <code>local -n</code> for example. But if you are looking for them, this is usually the sign that the script is growing out of the shell.</p>
''', kw=['mapfile', 'readarray', 'read -a', 'array from file', 'array from glob', 'join array', '"${a[*]}"', 'IFS join', 'sort an array', 'pass array to function', 'split string into array'])

K.lesson('options', 'Command-line options with getopts', f'''
<h3>The coffee machine with switches</h3>
<p>At a good coffee machine there are two kinds of controls. There are switches that are either on or off: with milk, without milk. And there is a dial that needs a value: strength 1 to 5. Then you press the button. Nobody has to remember in which order it is done.</p>
<p>Proper commands have this too. <code>ls -l</code> is a switch. <code>head -n 5</code> is a dial with a value. If your script only knows <code>$1</code>, <code>$2</code> and <code>$3</code>, everybody has to remember what stood in which place. After the third argument that is unreasonable. For this there is <code>getopts</code>.</p>
{shape('The getopts loop', """usage() { echo "usage: ${0##*/} [-v] [-n COUNT] FILE..." >&2; exit 2; }
verbose=0 count=10
while getopts ":vn:" opt; do     # n: means -n takes a value
  case $opt in
    v)  verbose=1 ;;
    n)  count=$OPTARG ;;
    :)  echo "-$OPTARG needs a value" >&2; usage ;;
    \\?) echo "unknown option -$OPTARG" >&2; usage ;;
  esac
done
shift $(( OPTIND - 1 ))          # now "$@" holds only the files""")}
{table(['Part', 'Meaning'], [
    ['<code>":vn:"</code>', 'the option letters. A colon after a letter means it takes a value. A leading colon means you print the errors yourself'],
    ['<code>$opt</code>', 'the letter found, : when a value is missing, ? for an unknown option'],
    ['<code>$OPTARG</code>', 'the value of an option, or the bad letter in the : and ? cases'],
    ['<code>$OPTIND</code>', 'the index of the next argument to read, so shift $(( OPTIND - 1 )) drops the options']])}
<p>The text <code>":vn:"</code> is the description of the control panel. A <code>v</code>: a switch. An <code>n</code> with a colon behind it: a dial, a value has to follow. The colon right at the front means: if something is wrong, do not grumble yourself, tell me, and I will say it.</p>
<p>In every pass of the loop getopts takes the next option and puts its letter into <code>$opt</code> and its value into <code>$OPTARG</code>. The <code>case</code> then distributes. When there are no more options, the loop ends. And the line <code>shift $(( OPTIND - 1 ))</code> clears away everything that has been read, so that in <code>"$@"</code> only the files are left. If you forget it, your script tries to open a file called <code>-v</code>.</p>
{run('getopts in a real script', """cat > head2.sh <<'EOF'
#!/bin/bash
usage() { echo "usage: ${0##*/} [-v] [-n COUNT] FILE..." >&2; exit 2; }
verbose=0 count=3
while getopts ":vn:" opt; do
  case $opt in
    v)  verbose=1 ;;
    n)  [[ $OPTARG =~ ^[0-9]+$ ]] || { echo "-n needs a number" >&2; usage; }
        count=$OPTARG ;;
    :)  echo "-$OPTARG needs a value" >&2; usage ;;
    \\?) echo "unknown option -$OPTARG" >&2; usage ;;
  esac
done
shift $(( OPTIND - 1 ))
(( $# )) || usage
for f in "$@"; do
  (( verbose )) && echo "== $f (first $count lines) =="
  head -n "$count" -- "$f"
done
EOF
bash head2.sh -v -n 2 fruits.txt poem.txt
bash head2.sh -vn1 notes.txt
bash head2.sh -n; echo "status $?"
bash head2.sh -x notes.txt; echo "status $?"
bash head2.sh -n two notes.txt; echo "status $?"
bash head2.sh -- -v 2>&1 | head -1""", note='-v and -n 2 were read in order, then shift left only the two files. Grouped -vn1 worked as well. A missing value, an unknown letter and a non-number each gave a clear message and status 2. After --, getopts stopped, so -v was treated as a file name.')}
<p>Look at how many different ways of calling it are dealt with here. Separately, <code>-v -n 2</code>. Together, <code>-vn1</code>, as people like to type it. Forgotten value. Unknown letter. A word where a number belongs. Every single one gets a clear answer and status 2. This is what makes the difference between a script that you use yourself and one that you can give to somebody.</p>
<p>The last call has two dashes in it. <code>--</code> means &ldquo;from here on no more options&rdquo;. Everything after that is a name, even if it begins with a dash. This is how you get rid of a file that is called <code>-v</code>.</p>
{shape('Long options with a while and case loop', """while (( $# )); do
  case $1 in
    -v|--verbose)   verbose=1 ;;
    -n|--count)     count=$2; shift ;;
    --count=*)      count=${1#*=} ;;
    --)             shift; break ;;
    -*)             echo "unknown option $1" >&2; exit 2 ;;
    *)              break ;;
  esac
  shift
done""", note='getopts reads only one-letter options. For --long options, scripts loop over the arguments with case and shift, as here. The external getopt program from util-linux can also parse long options.')}
<p>getopts only knows options with one letter. If you want long ones, such as <code>--verbose</code>, there is the second pattern: a loop that looks at the first argument, deals with it and throws it away with <code>shift</code>. It is longer to write but has no secrets.</p>
<h3>Good manners for a script</h3>
<p>A few things have become customary, and whoever sticks to them makes life easier for everybody. <code>-h</code> shows a short help text and ends with status 0, since asking for help is not a mistake. <code>-v</code> means more talkative, <code>-q</code> means quieter, <code>-n</code> often means &ldquo;only pretend&rdquo;. And the usage line names square brackets for what can be left out: <code>usage: head2.sh [-v] [-n COUNT] FILE...</code>. You have read these lines a hundred times. Now you can write them.</p>
{lab('Arrays and options', [
    ('Create an array <code>pets</code> with the values cat, dog and "guinea pig".', 'pets=(cat dog "guinea pig")', [{'cmd': r'pets=\('}]),
    ('Print the number of elements in pets.', 'echo ${#pets[@]}', [{'cmd': r'\$\{#pets\[@\]\}'}, {'out': '^3$'}]),
    ('Print the last element of pets with a negative index.', 'echo "${pets[-1]}"', [{'cmd': r'-1'}, {'out': '^guinea pig$'}]),
    ('Append fish to pets, then print all indexes.', 'pets+=(fish); echo ${!pets[@]}', [{'cmd': r'\+=\('}, {'out': '^0 1 2 3$'}]),
    ('Read the lines of fruits.txt into the array f with mapfile, then print how many there are.', 'mapfile -t f < fruits.txt; echo ${#f[@]}', [{'cmd': r'mapfile|readarray'}, {'out': '^8$'}]),
    ('Make an associative array <code>cap</code> with India mapped to Delhi, then print cap[India].', 'declare -A cap=([India]=Delhi); echo ${cap[India]}', [{'cmd': r'declare\s+-A'}, {'out': '^Delhi$'}]),
    ('Set the arguments with set -- -v -n 7 file, then run a getopts loop for "vn:" that prints n=7 for the -n option.', 'set -- -v -n 7 file; while getopts "vn:" o; do [ "$o" = n ] && echo "n=$OPTARG"; done', [{'cmd': r'getopts'}, {'out': '^n=7$'}])])}
<h3>The answer belongs before the work</h3>
<p>One more piece of advice on the order. Read all the options, check all of them, and only then begin to do something. A script that first deletes the old folder and then notices that the number of days is missing has done harm and helped nobody. It is like baking: first put everything on the table and see whether there are eggs. Whoever has already poured the milk into the flour before looking in the fridge has a problem that need not have existed.</p>
<h3>A second example: the lending counter of the ski club</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A ski club in a Norwegian valley lends out equipment. A script writes the labels: name, boot size, number of days. It was called like this: <code>label.sh Ingrid 39 5</code>. In the winter holidays somebody typed <code>label.sh Ingrid 5 39</code>. On the label it said size 5 and 39 days. It was noticed when the skis had not come back in February.</p>
<p>Eirik rebuilds it with getopts: <code>label.sh -s 39 -d 5 Ingrid</code>. The order no longer matters. While he is at it, he adds two checks. The size has to be between 25 and 50, the days between 1 and 14. And if no days are given, it is 1.</p>
<p>A week later one of the helpers asks whether there could also be a switch for children, with a different colour. That is one more letter in the text and one more line in the case. With the old version it would have been a fourth position that everybody would have had to learn.</p>
<p>At the end of the season he looks in the log. Eleven times somebody had been told &ldquo;size must be between 25 and 50&rdquo;. Eleven labels that would have been wrong.</p>
''', kw=['getopts', 'command-line options', 'OPTARG', 'OPTIND', 'shift', 'option string', 'leading colon', 'usage function', 'long options', '--', 'getopt'])

K.lesson('levels', 'Arrays and options from school to research', f'''
<h3>Where the shell stops being the right tool</h3>
<p>Arrays in bash can do one thing: a simple list, or a simple list with names. There is no list of lists. There are no real numbers with decimal places. If you catch yourself building keys such as <code>data["2026-11-23,asha,maths"]</code> in order to imitate a table, then stop. You are trying to transport a wardrobe on a bicycle. It can be done, and there are photographs of it. But there is a van standing next to it, and it is called Python.</p>
<p>The boundary is not a matter of length. It is a matter of the data. As long as your script mainly calls programs and passes on file names, the shell is unbeatable. As soon as it mainly works with data, that is, combining, calculating and restructuring, it is the wrong one.</p>
{ladder(
    '<p>An array is a numbered list of values under one name, starting at 0. An associative array uses words as keys. getopts reads options such as -v and -n 5 so a script behaves like a real tool.</p>',
    '<p>bash arrays are one-dimensional and sparse: indexes need not be consecutive, and ${#a[@]} counts only the elements that exist. Arrays cannot be exported to child processes, and a function receives an array only as its arguments. "${a[@]}" expands to one word per element, exactly like "$@".</p>',
    '<p>Associative arrays need bash 4.0 or later (macOS still ships bash 3.2, so scripts there use other tools or a newer bash). local -n gives a function a reference to the caller’s array. mapfile -d "" with find -print0 reads any file name safely, and -C with -c runs a callback every few lines. getopts follows POSIX: options before operands, -- ends them, and OPTIND must be reset to 1 before parsing a second list.</p>',
    '<p>Arrays in bash came from the Korn shell, and POSIX sh still has no arrays, so portable scripts use "$@" with set -- as their only list. Command-line conventions themselves are standardised in the POSIX Utility Syntax Guidelines (XBD chapter 12), and the GNU Coding Standards add long options. Research tools that generate argument parsers and shell completions from one description, such as docopt and argbash, aim to keep usage text, parsing and documentation in sync.</p>')}
{scene('the log summary tool', '<p>An operations team needed a tool to summarise error counts per service. <code>logsum.sh -s 2026-11-20 -t 10 /var/log/app/*.log</code> parses <code>-s</code> for the start date and <code>-t</code> for the top N with getopts, reads every log with mapfile, counts errors per service in an associative array, and prints the top entries through sort. A usage function and status 2 for bad options make it safe to call from cron and CI jobs.</p>')}
<h3>A wrong belief: an array is only something for programmers</h3>
<p>People who write scripts as a sideline often avoid arrays because they look like mathematics. They then write three variables, <code>file1</code>, <code>file2</code>, <code>file3</code>, and copy the same block three times. When a fourth is added, they copy again, and in the copy they forget to change one number. An array is simpler than the thing that it replaces. If you ever put a digit at the end of a variable name, that is the moment.</p>
<h3>What you should take with you</h3>
<ul><li>An array holds many values, each in its own hollow. The count begins at 0.</li><li>Always <code>"${{a[@]}}"</code> with quotation marks. Then nothing falls apart.</li><li>After removing one, the numbers of the others stay the same. So never count from 0 to the number.</li><li>With names instead of numbers: first <code>declare -A</code>, otherwise everything ends up in locker 0.</li><li><code>mapfile -t</code> reads a file, <code>(*.txt)</code> collects file names, and <code>args+=(...)</code> puts a command together safely.</li><li><code>getopts</code> for options with a letter. Do not forget the <code>shift</code> afterwards.</li></ul>
<p>Something for today: take a script of yours with two or three arguments and give it options, with sensible defaults and an <code>-h</code>. Then call it wrongly in five different ways. If it gives an answer each time that would have helped you on the first day, it is finished.</p>
''', kw=['sparse arrays', 'bash 4 associative arrays', 'macOS bash 3.2', 'local -n', 'mapfile -d', 'POSIX utility syntax', 'OPTIND reset', 'docopt', 'argbash', 'Korn shell arrays'])

K.quiz('e', 'Which index does the first element of a bash array have?', ['1', '0', '-1', 'a'], 1, 'Count from zero.', 'Arrays start at index 0.')
K.quiz('e', 'a=(x y z). What is ${#a[@]}?', ['2', '3', 'z', '0'], 1, 'Count the elements.', 'Three elements.')
K.quiz('e', 'How do you append the value w to the array a?', ['a=w', 'a+=(w)', 'a[w]', 'push a w'], 1, 'Plus equals with brackets.', 'a+=(w) appends.')
K.quiz('e', 'Which must come before using text keys in an array?', ['declare -a', 'declare -A', 'local', 'export'], 1, 'Capital A.', 'declare -A makes an associative array.')
K.quiz('m', 'a=(one "two three"). How many words does "${a[@]}" give?', ['3', '2', '1', '4'], 1, 'Quoted at sign.', 'Each element stays one word.')
K.quiz('m', 'a=(p q r s), then unset "a[1]". What is ${!a[@]}?', ['0 1 2', '0 2 3', '1 2 3', '0 1 2 3'], 1, 'Gaps stay.', 'The other indexes do not move.')
K.quiz('m', 'Which reads every line of hosts.txt into the array h?', ['h=$(cat hosts.txt)', 'mapfile -t h < hosts.txt', 'read h < hosts.txt', 'h=(hosts.txt)'], 1, 'mapfile.', 'mapfile -t gives one element per line.')
K.quiz('m', 'In getopts ":ab:c", which option takes a value?', ['a', 'b', 'c', 'none'], 1, 'Colon after the letter.', 'b: means -b needs a value.')
K.quiz('m', 'After the getopts loop, why run shift $(( OPTIND - 1 ))?', ['To reset getopts', 'To remove the options so "$@" holds only the remaining arguments', 'To count options', 'It is not needed'], 1, 'Drop what was read.', 'OPTIND points past the last option.')
K.quiz('h', 'With a leading colon in the option string, what is $opt when -n is given without its value?', ['n', '?', ':', 'empty'], 2, 'Silent mode.', 'A colon means a missing value, and OPTARG holds n.')
K.quiz('h', 'a=(1 2 3) and IFS=, in a subshell. What does echo "${a[*]}" print?', ['1 2 3', '1,2,3', '123', '1, 2, 3'], 1, 'Star joins with IFS.', 'The first character of IFS joins the elements.')
K.quiz('h', 'Without declare -A, what does m[asha]=1 m[ravi]=2 do?', ['Makes two keys', 'Treats both keys as arithmetic 0, so m[0] ends up as 2', 'Gives an error', 'Exports m'], 1, 'Index arithmetic.', 'In an indexed array the subscript is arithmetic, and an unset name is 0.')
K.quiz('x', 'Which bash version first had associative arrays?', ['2.0', '3.2', '4.0', '5.1'], 2, 'Not on old macOS bash.', 'They arrived in bash 4.0.')

K.calc('e', 'a=(10 20 30 40). What is ${a[2]}?', '30', 'Count from 0.', ['Index 0 is 10, index 1 is 20.', 'Index 2 is the third value.', eq('30')], check=30)
K.calc('e', 'a=(10 20 30 40). What is ${a[-1]} + ${a[0]}?', '50', 'Last plus first.', ['${a[-1]} is 40.', '${a[0]} is 10.', eq('40 + 10 = 50')], check=50)
K.calc('m', 'a=(a b c d e f). How many elements does "${a[@]:2:3}" give, and which is first?', '3', 'Start at index 2.', ['Index 2 is c.', 'Take 3: c, d, e.', eq('3 elements, starting with c')], check=3)
K.calc('m', 'a=(x y z), then a[7]=w. What is ${#a[@]}?', '4', 'Only existing elements count.', ['Indexes 0, 1, 2 and 7 exist.', '3 to 6 do not exist.', eq('4 elements')], check=4)
K.calc('m', 'nums=(4 8 15 16 23 42). With IFS=+, what does $(( ${nums[*]} )) give?', '108', 'Add them up.', ['4 + 8 + 15 = 27.', '27 + 16 + 23 = 66.', eq('66 + 42 = 108')], check=108)
K.calc('h', 'The script gets -v -n 5 a.txt b.txt. After the getopts loop for "vn:", what is OPTIND?', '4', 'Index of the next argument.', ['-v is argument 1, -n is 2, 5 is 3.', 'a.txt is argument 4.', eq('OPTIND = 4, so shift 3')], check=4)

K.must('Indexed arrays', 'a=(x "y z"), ${a[i]} from 0, ${a[-1]} last, "${a[@]}" all as words, ${#a[@]} count, ${!a[@]} indexes, a+=(v), unset "a[i]".')
K.must('Associative arrays', 'declare -A m first. m[key]=v, ${m[key]}, "${!m[@]}" keys in no order, [[ -v m[key] ]] to test.')
K.must('Filling and joining', 'files=(*.txt), mapfile -t lines < file, read -ra parts <<< "$s". "${a[*]}" joins with the first character of IFS.')
K.must('getopts', 'while getopts ":vn:" opt with case, $OPTARG for values, : and ? for errors, then shift $(( OPTIND - 1 )).')
K.must('Usage', 'A usage function that prints to stderr and exits with 2. Long options need a while and case loop.')

T = K.topic(
    slug='arrays-options', topic='arrays-options',
    step=(3, 'Functions and data', 'lx-script-3', 'Build scripts from named, tested pieces: functions with local variables, libraries, arrays and option parsing with getopts.', 'Intermediate'),
    title='Arrays and command-line options', short='Arrays and options', badge='3.2', minutes=55, added='2026-11-23',
    lead='Keep lists safely in arrays, look values up by name with associative arrays, fill and join arrays, and give your scripts real options with getopts.',
    desc='Indexed arrays with indexes, length, appends, unset, slices, negative indexes and gaps, "${a[@]}" versus "${a[*]}", associative arrays with declare -A and word counting, filling arrays from globs, mapfile and read -a, per-element expansion, passing arrays to functions, sorting, getopts with OPTARG, OPTIND, the leading colon and usage messages, and long options with while and case.',
    summary='Indexed and associative arrays, mapfile and read -a, and getopts.',
    keywords=['array', 'associative array', 'declare -A', 'mapfile', 'readarray', 'read -a', 'getopts', 'OPTARG', 'OPTIND', 'options', 'usage'],
    recap='<p>Arrays hold lists with spaces intact: "${a[@]}" gives every element, ${#a[@]} counts them and indexes can have gaps. declare -A gives text keys. mapfile and read -a fill arrays, and getopts with case and shift turns a script into a tool with real options.</p>')
