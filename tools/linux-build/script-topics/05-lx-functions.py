# Shell scripting 3.1: functions. Defining with name() { } and the function keyword, arguments inside a function,
# return statuses versus output, capturing output with $( ), local and dynamic scope, FUNCNAME, recursion, functions
# with redirections, subshell bodies, sourcing a library, die and log helpers, the main "$@" layout. Sources: bash(1)
# sections FUNCTIONS, SHELL BUILTIN COMMANDS (return, local, declare -f -F, source, unset -f, export -f), Shell
# Variables (FUNCNAME), the GNU Bash Reference Manual 3.3.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('define', 'Defining and calling a function', f'''
<h3>&ldquo;The usual, please&rdquo;</h3>
<p>There is a café in which you are a regular. On the first day you said: &ldquo;A large coffee, with a little milk, no sugar, and a croissant, but please not warmed up.&rdquo; On the tenth day you say: &ldquo;The usual.&rdquo; The waitress knows what it means. Two words stand for five steps.</p>
<p>A function is this agreement between you and the shell. You give a name to a group of commands. After that the name is enough. It behaves like any other command. You can hand arguments to it, put it in a pipe, or use it after an <code>if</code>.</p>
{shape('Two ways to write a function', """name() {
  commands           # $1 $2 ... "$@" are the function's arguments
}

function name {      # the bash keyword form, same result
  commands
}""")}
<p>Two ways of writing it, one meaning. Take the first. It works in every shell.</p>
{run('Functions, run for real', """greet() {
  echo "Hello, $1! You gave $# argument(s)."
}
greet Asha
greet "Ravi Kumar" extra
type greet
backup() {
  local src=$1 dest=${2:-backup}
  mkdir -p "$dest" && cp -- "$src" "$dest/" && echo "copied $src to $dest/"
}
backup notes.txt
backup poem.txt archive
declare -F
unset -f greet
greet Meera""", note='Each call gets its own $1 and $#. type shows the stored body. backup used ${2:-backup} as a default folder. declare -F lists the names of all functions. After unset -f, greet is gone and bash reports command not found.')}
<p>Look at <code>greet</code>. Inside the function <code>$1</code> is what was given to it. The script may have been started with quite different words, and the function does not notice anything of them. That is how it should be. If you say &ldquo;the usual&rdquo; to the waitress, it does not matter to her what you ordered at the baker&rsquo;s.</p>
<p><code>backup</code> shows a pattern that you can adopt for every function: in the first line the arguments are given proper names. <code>local src=$1 dest=${{2:-backup}}</code>. From then on you read src and dest and not 1 and 2. After half a year nobody knows any more what <code>$3</code> was.</p>
<p><code>type</code> shows you what is behind a name. This is worth doing if you find a function in somebody else&rsquo;s configuration and are wondering what it does.</p>
{note('A function must be defined before the line that calls it runs. In a script, put all functions at the top and the main commands at the bottom.', 'tip')}
<p>The order that this note speaks of follows from the way in which bash reads. It goes from top to bottom. When it arrives at a function, it does not carry it out but only remembers it: &ldquo;aha, that is what the usual means&rdquo;. If somebody says &ldquo;the usual&rdquo; before that has been explained, it can only look puzzled.</p>
<h3>What a function is not</h3>
<p>A function lives in the shell in which it was defined. If you close the window, it is forgotten. If you start a script, the script does not know it, just as the new waitress in the café across the road does not know what &ldquo;the usual&rdquo; is. This leads to a question that everybody asks sooner or later: should it be a function, an alias or a script?</p>
<p>Take an alias if you only want to type less. Take a function in your <code>.bashrc</code> if it has to change something in your own shell, the folder for example, or if it is a small thing for you alone. Take a script in your folder <code>~/bin</code> if other programs are to use it too, if it is to run at night, or if somebody else needs it. If you are unsure, take a script. It is the only one of the three that is still there when somebody else sits down at the computer.</p>
<h3>When is it worth it</h3>
<p>There are three good reasons to make a function. You need the same thing in two places. Or you want to give a difficult passage a name, even if you need it only once. <code>if disk_is_nearly_full; then</code> can be read by everybody. <code>if (( $(df --output=pcent / | tail -1 | tr -d ' %') &gt; 90 )); then</code> has to be deciphered every time. And the third: you want to be able to try a piece out on its own, without starting the whole script.</p>
<p>The second is the one that is most underestimated. A good name saves you a comment, and unlike a comment it can never contradict what is done, because it is what is called.</p>
''', kw=['function', 'define a function', 'call a function', 'name() { }', 'function keyword', 'function arguments', 'type', 'declare -F', 'unset -f'])

K.lesson('return', 'Getting results out: status, output and variables', f'''
<h3>Three ways of answering</h3>
<p>You send somebody into the cellar. There are three ways in which he can tell you what he found. He nods or shakes his head. He calls something up the stairs. Or he writes it on the slip of paper that you gave him.</p>
<p>A function also has these three ways, and beginners mix them up, because in other languages there is only one.</p>
{table(['Way', 'How', 'Use it for'], [
    ['Exit status', '<code>return N</code> (0 to 255). Without return, the status of the last command', 'yes or no answers, used with if, && and ||'],
    ['Output', '<code>echo</code> or <code>printf</code> the result, catch it with <code>v=$(fn ...)</code>', 'text and numbers'],
    ['A variable', 'set a global, or write into a name given by the caller with <code>printf -v "$1"</code>', 'avoiding the subshell of $( ), several results']])}
<p>The nod is the exit status. You set it with <code>return</code>, and it is good only for yes or no. It is a number between 0 and 255 and is not meant for results.</p>
<p>Calling out is the output. The function writes its answer with <code>echo</code>, and the caller catches it with <code>$( )</code>. This is the way for texts and numbers.</p>
<p>The slip of paper is a variable that the function fills in. You rarely need this, for example if there is more than one result, or if speed matters.</p>
{run('Three ways to return', """is_even() { (( $1 % 2 == 0 )); }
for n in 3 8; do
  if is_even "$n"; then echo "$n is even"; else echo "$n is odd"; fi
done
check_file() {
  [ -f "$1" ] || { echo "missing: $1" >&2; return 2; }
  return 0
}
check_file nothere.txt; echo "status $?"
square() { echo $(( $1 * $1 )); }
area=$(square 12)
echo "area is $area"
to_upper() { printf -v "$1" '%s' "${2^^}"; }
to_upper shout "quiet please"
echo "$shout"
fact() {
  (( $1 <= 1 )) && { echo 1; return; }
  echo $(( $1 * $(fact $(( $1 - 1 ))) ))
}
echo "5! = $(fact 5)"
r() { return 300; }; r; echo "return 300 gives $?\"""", note='is_even returns the status of (( )), so it works directly in if. check_file sends its message to stderr and returns 2. square prints its answer and $( ) catches it. printf -v wrote into the variable named by the first argument. fact calls itself, a recursive function. Statuses are 8 bits, so 300 became 44.')}
<p><code>is_even</code> consists of a single condition. It has no return and no echo. Its nod is the nod of the last command in it. And because it is a nod, you can write <code>if is_even "$n"</code>. It reads like a sentence.</p>
<p><code>check_file</code> nods and calls out. But what it calls out goes into the second chute, <code>&gt;&amp;2</code>. That is important. If it called into the first, whoever catches its answer would get the complaint as a result.</p>
<p><code>square</code> calls out its answer, and <code>area=$(square 12)</code> catches it. Now a trap that everybody falls into once: if you write an additional <code>echo "calculating..."</code> into such a function in order to see what is happening, then that ends up in the result too. area is then &ldquo;calculating... 144&rdquo;. Messages for people belong in <code>&gt;&amp;2</code>, always.</p>
<p><code>return 300</code> gives 44. A nod has room for only 256 values. After 255 it begins again from zero, and 300 minus 256 is 44. It is like the old mileage counters in cars, which went back to zero after 99,999. That is why results do not belong in the nod.</p>
<p><code>fact</code> calls itself. The factorial of 5 is 5 times the factorial of 4, and so on, until it says at 1: that is simply 1. The programmers call this recursion. In the shell it is a nice trick and not a good habit, since a new process is started for each step.</p>
{note('return is for statuses, not data. return 1000 or return "text" cannot carry a result. Print the value and capture it with $( ) instead.', 'warn')}
''', kw=['return', 'exit status of a function', 'return value', 'command substitution', 'printf -v', 'recursion', 'factorial', 'function in if', 'status is 8 bits'])

K.lesson('scope', 'local variables and dynamic scope', f'''
<h3>Whose pencil is this</h3>
<p>In a shared office there is one jar with pencils on the table in the middle. Everybody takes from it, and everybody puts them back. At some point you reach for the red one that you had put down only a moment ago, and it is gone. A colleague needed it for a second. He meant no harm. It was lying there, after all.</p>
<p>In bash all variables lie on this table in the middle. If a function sets <code>n=5</code>, then the <code>n</code> of the main program is now 5 too, even if it is something quite different. This is unusual. In most languages what a function does stays inside it. In bash you have to ask for it, with the word <code>local</code>. &ldquo;This pencil is mine, and I take it with me when I leave.&rdquo;</p>
{play('lx-scope')}
<p>Set f to declare x as local in the animation, and then not. Each time watch what the main program has in its hand afterwards. Then look at g. It is called by f and does not say a word about x itself. And still it sees the x of f, not that of the main program. In bash you see the pencils of everyone who has called you. This is known as dynamic scope. You do not need to make use of it. It is enough to know that it exists, in case a variable has a value that you cannot explain.</p>
{run('local and global, run for real', """total=0
add_bad()  { total=$(( total + $1 )); tmp=$1; }
add_good() { local tmp=$1; total=$(( total + tmp )); }
add_bad 5; add_good 7
echo "total=$total tmp=$tmp"
x=main
show() { echo "show sees x=$x"; }
caller_fn() { local x=caller; show; }
caller_fn
show
where() { echo "I am ${FUNCNAME[0]}, called by ${FUNCNAME[1]:-the script}"; }
outer() { where; }
outer
counter=0
bump() { (( counter++ )); }
bump; bump; echo "counter=$counter"
v=$(bump; echo "$counter"); echo "inside \\$( ): $v, outside: $counter"
in_sub() ( cd /tmp; pwd )
in_sub; pwd""", note='add_bad leaked tmp into the script, add_good kept it local. show saw the caller’s local x, which is dynamic scope. FUNCNAME lists the function names on the call stack. A function called inside $( ) runs in a subshell, so its change to counter was lost. A body in round brackets always runs in a subshell, so its cd did not move the script.')}
<p><code>add_bad</code> leaves <code>tmp=5</code> lying around. <code>add_good</code> does the same work and tidies up after itself. In a script with ten lines this does not matter. In one with two hundred, in which three functions all use a variable <code>i</code> or <code>tmp</code> or <code>file</code>, you search for the mistake for an afternoon.</p>
<p>Look at the third last example too. The counter is increased inside <code>$( )</code>. In there it is 3. Outside it is still 2. You know why: <code>$( )</code> is a child, and children take their copy with them when they go. So a function that is supposed to change something may not be called in this way.</p>
<p>And at the very end a variation with round instead of curly brackets, <code>in_sub() ( ... )</code>. The whole function then runs in a child. It may change the folder and rearrange everything, and nothing of it is left behind. For anything that has to go somewhere briefly this is very practical.</p>
{note('Start every function by copying its arguments into local variables with clear names: local file=$1 count=${2:-10}. It documents the function and protects the rest of the script.', 'tip')}
<h3>A second example: the counter in the cloakroom</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a theatre in the west of Romania the ushers want to know how many coats are hanging on each floor. Horia has written a script for it which goes through the floors with a loop, <code>for i in 1 2 3 4</code>, and calls a function for each that adds up the rows. On the first evening it reports the first floor only. Then it stops, without a message.</p>
<p>He puts <code>set -x</code> in front and looks. In the function there is also a loop, and it too uses <code>i</code>. The first floor has 30 rows. After the function <code>i</code> is 30. The outer loop takes the next one from its list all the same. But in between he had written <code>[ "$i" -ge 4 ] &amp;&amp; break</code>, in order to stop at the top floor. 30 is greater than 4.</p>
<p>He writes <code>local i</code> into the function. One word. After that all four floors are there.</p>
<p>What he tells the others afterwards is not the word. It is how he found it. He had stared at the function for an hour, because he was sure that the outer loop was right. It was right. It was only that somebody had borrowed its pencil.</p>
''', kw=['local', 'global variable', 'dynamic scope', 'call stack', 'FUNCNAME', 'subshell', 'function in $( )', 'function body in ( )', 'variable leak'])

K.lesson('library', 'Function libraries and the main layout', f'''
<h3>The toolbox in the hall</h3>
<p>If you live in a block of flats, not everybody needs a drill of their own. There is one in the hall cupboard. If it is repaired, it is repaired for everybody. If everybody has their own, seven are broken, and nobody knows which.</p>
<p>As soon as you need the same function in a second script, it moves to a file of its own. Such a file is called a library. The scripts fetch it with <code>source</code>.</p>
{run('A small library and a script that uses it', """mkdir -p lib
cat > lib/log.sh <<'EOF'
# lib/log.sh: logging helpers, load with source
[[ -n ${LOG_SH_LOADED:-} ]] && return 0
LOG_SH_LOADED=1
_say() { printf '%s [%s] %s\\n' "$(date +%H:%M)" "${FUNCNAME[2]:-main}" "$*" >&2; }
log()  { _say "$*"; }
die()  { _say "ERROR: $*"; exit 1; }
EOF
cat > report.sh <<'EOF'
#!/bin/bash
source "$(dirname "$0")/lib/log.sh"
source "$(dirname "$0")/lib/log.sh"
count_lines() { wc -l < "$1"; }
main() {
  [ $# -ge 1 ] || die "usage: report.sh FILE..."
  local f
  for f in "$@"; do
    [ -r "$f" ] || die "cannot read $f"
    echo "$f: $(count_lines "$f") lines"
  done
  log "done with $# file(s)"
}
main "$@"
EOF
bash report.sh fruits.txt poem.txt 2>&1 | sed 's/^[0-9][0-9]:[0-9][0-9]/HH:MM/'
bash report.sh 2>&1 | sed 's/^[0-9][0-9]:[0-9][0-9]/HH:MM/'; echo "status ${PIPESTATUS[0]}"
bash report.sh nothere.txt 2>&1 | sed 's/^[0-9][0-9]:[0-9][0-9]/HH:MM/'""", note='The library guards itself with LOG_SH_LOADED, so loading it twice is harmless. log and die write to stderr through _say, which prints the time and the name of the function that called log or die, FUNCNAME[2]. die then exits with status 1, which PIPESTATUS[0] shows even through the pipe. main "$@" passes every script argument to main unchanged. The sed only replaces the clock time so this page does not change on every build.')}
<p>In this example there are several things that belong together, and it pays to look at them one by one.</p>
<p><code>log</code> and <code>die</code> are the two functions that you will want in almost every script. The first writes a message with the time, in the second chute. The second does the same and ends the script. With this a check becomes a single line that reads like English: <code>[ -r "$f" ] || die "cannot read $f"</code>. Readable, or die.</p>
<p><code>source "$(dirname "$0")/lib/log.sh"</code> looks complicated and has a reason. <code>dirname "$0"</code> is the folder in which the script lies. If you simply wrote <code>source lib/log.sh</code>, it would look for the library in the folder in which you are standing at the moment. It would then work on your computer and fail as soon as somebody starts it from somewhere else, cron for example.</p>
<p>And at the bottom stands <code>main "$@"</code>. The whole script consists of functions, and only the last line sets everything in motion. This has two advantages. You see at once where it begins. And bash has to read the whole file before anything happens. If you change it while it is running, nothing goes wrong any more.</p>
<h3>The form of a script that grows old gracefully</h3>
<p>With this you have the plan that most good scripts have in common. At the top the first line and a comment saying what it is for. Then the settings, that is, everything that somebody might want to change. Then the functions, small, each with one task. Then <code>main</code>, which reads like a table of contents: check, fetch, calculate, write, clear up. And right at the bottom the one call.</p>
<p>You do not need this for eight lines. But you will notice when it is time: when you are scrolling back and forth and looking for a place.</p>
{lab('Write and use functions', [
    ('Define a function <code>hi</code> that prints <code>Hi, NAME</code> with its first argument, then call it with Asha.', 'hi() { echo "Hi, $1"; }; hi Asha', [{'cmd': r'hi\s*\(\)\s*\{'}, {'out': '^Hi, Asha$'}]),
    ('Define <code>double</code> that prints twice its argument with $(( )), and store double 21 in the variable d.', 'double() { echo $(( $1 * 2 )); }; d=$(double 21)', [{'env': ['d', '42']}]),
    ('Define <code>is_big</code> that succeeds when its argument is over 100, then run is_big 500 && echo big.', 'is_big() { (( $1 > 100 )); }; is_big 500 && echo big', [{'cmd': r'is_big'}, {'out': '^big$'}]),
    ('Set x=outside. Define <code>f</code> that sets a local x=inside and prints it. Call f, then print $x.', 'x=outside; f() { local x=inside; echo $x; }; f; echo $x', [{'cmd': r'\blocal\b'}, {'out': '^inside$'}, {'env': ['x', 'outside']}]),
    ('Write <code>lib.sh</code> containing a function <code>shout</code> that prints its arguments in capitals, then load it with source and run shout hello.', "printf 'shout() { echo \"${*^^}\"; }\\n' > lib.sh; source lib.sh; shout hello", [{'has': ['lib.sh', 'shout']}, {'out': '^HELLO$'}]),
    ('List the names of all defined functions.', 'declare -F', [{'out': 'declare -f hi'}])])}
''', kw=['function library', 'source', 'include guard', 'log function', 'die function', 'main "$@"', 'script layout', 'stderr logging', 'FUNCNAME[1]'])

K.lesson('levels', 'Functions from school to research', f'''
<h3>What it costs</h3>
<p>A function costs almost nothing. bash looks up the name in a list and goes on working. A program on the disk costs about a thousandth of a second, since a process has to be started for it. And <code>$(function)</code> costs almost as much as a program, since a child is made for it. For a script that runs once a day this does not matter. In a loop with a hundred thousand passes it does. There you take the third way, the slip of paper, and write the result into a variable with <code>printf -v</code>.</p>
<p>Newer versions of bash, from 5.3 on, have a form that catches the output without making a child: <code>${{ command; }}</code>, with a space after the opening bracket. You will meet it more often in the coming years. In scripts that are also to run on older computers you cannot use it yet.</p>
{ladder(
    '<p>A function is a named list of commands. You define it once and call it by name with arguments. It answers with a status, or prints a result that you can catch with $( ).</p>',
    '<p>Functions run in the current shell, so they can change variables and the current folder, unless they run inside $( ), a pipeline or a ( ) body. Variables are global unless declared local, and scope is dynamic. return sets an 8-bit status, and the positional parameters are saved and restored around each call.</p>',
    '<p>local -n declares a nameref, a variable that refers to another variable by name, so a function can fill an array the caller chose. export -f makes a function visible to child bash processes through the environment, a feature that was involved in the Shellshock bug (CVE-2014-6271) when old bash versions ran code found after a function definition in an environment variable. Redirections written after a function body apply to every call, and declare -f prints the body.</p>',
    '<p>Dynamic scoping, used by bash and early Lisp, contrasts with the lexical scoping of most modern languages. Programming language research treats it as harder to reason about, because a function’s meaning depends on its callers. Tools such as bats-core (Bash Automated Testing System) and shUnit2 test shell functions one by one, and sourcing a script whose last line is guarded with [[ ${BASH_SOURCE[0]} == "$0" ]] && main "$@" lets tests load its functions without running it.</p>')}
{scene('the shared deploy helpers', '<p>A team had the same twenty lines of logging, retry and lock code copied into nine deploy scripts. They moved it into <code>lib/common.sh</code> with <code>log</code>, <code>die</code>, <code>retry</code> and <code>with_lock</code> functions, all using local variables. Each script became a short <code>main</code> function. When the retry logic needed a fix, one change in the library fixed all nine scripts, and bats tests now check every helper.</p>')}
<h3>Reading other people&rsquo;s functions</h3>
<p>On every Linux computer there are hundreds of functions already. The completion of words with the Tab key consists of nothing else. If you type <code>declare -F | wc -l</code> in your terminal, you will be surprised. And with <code>type</code> or <code>declare -f name</code> you can read every one of them. It is a good school. You see how experienced people name their variables, where they put <code>local</code>, and how they deal with a missing argument. Some of it is beautiful and some of it is not, and with a little practice you can tell which.</p>
<h3>Can one test this</h3>
<p>Many people believe that shell scripts cannot be tested. As soon as they consist of functions, it is quite simple. You load the library with <code>source</code>, call a function with an input of which you know what has to come out, and compare. There is a small tool for this called bats, in which such tests are written almost like sentences. But three lines with <code>[ "$(square 12)" = 144 ] || echo "square is broken"</code> are already a test, and better than none.</p>
<p>For this to work, a file may not do anything when it is loaded. If the script sets off as soon as you only want to take a function out of it, nobody can test it. So at the bottom of a file that is to be both, script and library, stands this line: <code>[[ ${{BASH_SOURCE[0]}} == "$0" ]] &amp;&amp; main "$@"</code>. It means: only if I was called directly and not merely loaded.</p>
<h3>A wrong belief: the more functions, the better</h3>
<p>There are scripts in which each function has two lines and calls the next, and whoever wants to know what happens has to jump through the file nine times. A function should save the reader a thought. If you have to look inside it every time in order to know what it does, it does not save anything. Its name is either not good, or it is superfluous. Try it by reading <code>main</code> aloud to somebody who does not know the script. If they understand what will happen, you have divided it up well.</p>
<h3>What you should take with you</h3>
<ul><li>A function is a name for several commands. It has its own <code>$1</code>, <code>$2</code> and <code>"$@"</code>.</li><li>Nod with <code>return</code>, for yes and no. Call out with <code>echo</code>, for results. Messages go to <code>&gt;&amp;2</code>.</li><li>Everything in a function is on the common table, unless you write <code>local</code> in front.</li><li>Define first, then call. <code>main "$@"</code> as the last line.</li><li>What two scripts need belongs in a file of its own, loaded with <code>source</code>.</li></ul>
<p>Something for today: take the script from the chapter on first scripts and divide it into functions, with a <code>main</code> at the end. Then add <code>log</code> and <code>die</code> from the example. Compare the two versions. The second is longer, and still you will read it faster.</p>
''', kw=['nameref', 'local -n', 'export -f', 'Shellshock', 'CVE-2014-6271', 'dynamic vs lexical scope', 'bats', 'shUnit2', 'BASH_SOURCE', 'testing shell functions'])

K.quiz('e', 'Which line defines a function called hello?', ['<code>hello: { echo hi }</code>', '<code>hello() { echo hi; }</code>', '<code>def hello: echo hi</code>', '<code>func hello echo hi</code>'], 1, 'Name, brackets, braces.', '<code>name() { commands; }</code> defines a function.')
K.quiz('e', 'Inside a function, what is $1?', ['The first argument of the script', 'The first argument of the function call', 'The function name', 'Always empty'], 1, 'Its own arguments.', 'Each call has its own positional parameters.')
K.quiz('e', 'Which keyword keeps a variable inside its function?', ['my', 'var', 'local', 'private'], 2, 'local.', 'local limits the variable to the function.')
K.quiz('e', 'How do you load functions from lib.sh into the current shell?', ['run lib.sh', 'source lib.sh', 'import lib.sh', 'bash lib.sh'], 1, 'Run it here.', 'source runs the file in the current shell.')
K.quiz('m', 'What is the usual way to get text back from a function?', ['return "text"', 'Print it and use v=$(fn)', 'exit "text"', 'export it'], 1, 'Output.', 'Capture the output with $( ).')
K.quiz('m', 'A function has no return line. What status does it give?', ['Always 0', 'The status of its last command', 'Always 1', '255'], 1, 'Last command.', 'Without return, the last status is used.')
K.quiz('m', 'Without local, what happens when a function sets tmp=5?', ['tmp exists only in the function', 'tmp becomes a global variable', 'It is an error', 'tmp is exported'], 1, 'Global by default.', 'Variables are global unless declared local.')
K.quiz('m', 'Why does main "$@" sit on the last line of a script?', ['It is required by bash', 'It passes all script arguments to main after every function is defined', 'It exports main', 'It makes main local'], 1, 'Defined first, called last.', 'All functions exist by then and the arguments stay intact.')
K.quiz('m', '<code>f() { local x=in; g; }</code>, <code>g() { echo $x; }</code> and x=out. What does f print?', ['out', 'in', 'nothing', 'an error'], 1, 'Dynamic scope.', 'g sees the local x of its caller f.')
K.quiz('h', 'count=0 and <code>bump() { (( count++ )); }</code>. What is count after v=$(bump)?', ['1', '0', '2', 'empty'], 1, 'Subshell.', 'bump ran inside $( ), so the change was lost.')
K.quiz('h', 'What status does a function give after return 256?', ['256', '0', '255', '1'], 1, '8 bits.', '256 mod 256 = 0.')
K.quiz('h', 'Which writes a result into a variable named by the caller?', ['echo > $1', 'printf -v "$1" "%s" "$value"', 'return $1', 'export $1'], 1, 'printf -v.', 'printf -v assigns to the named variable.')
K.quiz('x', 'Which 2014 bug involved bash functions passed through the environment?', ['Heartbleed', 'Shellshock', 'Spectre', 'Log4Shell'], 1, 'CVE-2014-6271.', 'Shellshock ran code after an exported function definition.')

K.calc('e', '<code>f() { echo $#; }</code>. What does f a "b c" d print?', '3', 'Quotes keep one argument.', ['a is one.', '"b c" is one.', eq('a, b c, d = 3')], check=3)
K.calc('e', '<code>square() { echo $(( $1 * $1 )); }</code>. What is $(square 15)?', '225', 'Times itself.', ['15 × 15.', '= 225.', eq('225')], check=225)
K.calc('m', 'fact 6 with the recursive fact function. What is printed?', '720', '6 × 5 × 4 × 3 × 2 × 1.', ['6 × 5 = 30.', '30 × 4 × 3 = 360.', eq('360 × 2 × 1 = 720')], check=720)
K.calc('m', 'fact 6 calls itself until the argument is 1. How many calls of fact happen in total?', '6', 'One per number.', ['fact 6, 5, 4, 3, 2 each call the next.', 'fact 1 stops.', eq('6 calls')], check=6)
K.calc('m', 'A function ends with return 257. What is $? afterwards?', '1', 'Mod 256.', ['Statuses keep 8 bits.', '257 − 256.', eq('1')], check=1)
K.calc('h', 'fib() returns fib(n−1) + fib(n−2), with fib 0 = 0 and fib 1 = 1. What is fib 10?', '55', 'Build up the sequence.', ['0, 1, 1, 2, 3, 5, 8.', '13, 21, 34.', eq('fib 10 = 55')], check=55)

K.must('Define and call', '<code>name() { ...; }</code> or <code>function name { ...; }</code>. Call it like a command. Inside, $1, $# and "$@" are the call’s own arguments.')
K.must('Results', 'Status with return N (0 to 255) for yes or no. Text and numbers by printing and catching with v=$(fn). printf -v NAME to set a variable.')
K.must('Scope', 'Variables are global unless declared local. Scope is dynamic, so a function sees its caller’s locals. $( ) and pipelines run functions in a subshell.')
K.must('Libraries', 'Keep helpers in a file and load it with source. Guard it against double loading. log to stderr, die to log and exit 1.')
K.must('Layout', 'Settings, then functions, then main() and a last line main "$@".')

T = K.topic(
    slug='functions', topic='functions',
    step=(3, 'Functions and data', 'lx-script-3', 'Build scripts from named, tested pieces: functions with local variables, libraries, arrays and option parsing with getopts.', 'Intermediate'),
    title='Functions, scope and libraries', short='Functions', badge='3.1', minutes=50, added='2026-11-23',
    lead='Split scripts into named functions: define and call them, return statuses and values, keep variables local, understand dynamic scope, and share helpers through a sourced library.',
    desc='Defining functions with name() and the function keyword, arguments inside functions, return statuses, returning text with $( ), printf -v, recursion, local variables and dynamic scope, FUNCNAME, functions in subshells, unset -f and declare -F, libraries loaded with source and guarded against double loading, log and die helpers, the main "$@" layout, namerefs, export -f and Shellshock.',
    summary='Functions, return statuses and values, local and dynamic scope, libraries and main "$@".',
    keywords=['function', 'return', 'local', 'scope', 'dynamic scope', 'source', 'library', 'main', 'FUNCNAME', 'recursion', 'printf -v'],
    recap='<p>A function is a named list of commands with its own $1 and "$@". It answers with a status from return or prints a value for $( ). local keeps helper variables private, scope is dynamic, and libraries loaded with source share helpers between scripts.</p>')
