# Shell scripting 4.1: robust scripts. set -e, set -u and set -o pipefail with the exact errexit exceptions, trap on
# EXIT, ERR, INT and TERM, mktemp and cleanup, LINENO and BASH_COMMAND, bash -n and bash -x with PS4, ShellCheck,
# command -v, readonly, umask, --, flock locks, dry runs and idempotent steps. Sources: bash(1) sections SHELL BUILTIN
# COMMANDS (set, trap, command, readonly, umask), Shell Variables (LINENO, BASH_COMMAND, PS4, PIPESTATUS), SIGNALS,
# mktemp(1), flock(1), the ShellCheck wiki for the SC codes quoted, the GNU Bash Reference Manual 4.3.1.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('strict', 'Stop on the first error: set -e, -u and pipefail', f'''
<h3>The assembly line without a stop button</h3>
<p>In a factory for wardrobes there is an assembly line. At the third station a robot puts in the screws. One day the box with the screws is empty. The robot goes on turning, in the air. The line goes on moving. At station four the doors are hung, at station five it is painted, at station six it is packed. In the evening there are two hundred wardrobes in the lorry, and not one has a screw in it.</p>
<p>In a good factory there hangs a red cord at every station. If something is missing, somebody pulls it, and the whole line stops. That is annoying for ten minutes. The other thing is annoying for three weeks.</p>
<p>A shell script is by nature a line without a cord. If the third command fails, it writes a message, and then the fourth is carried out. This is how it was intended for people typing at a keyboard. If a command fails, you do not want the shell to go away. But at night, when nobody is reading the message, it is the wrong behaviour.</p>
<p>There are three switches with which you put the cord in.</p>
{table(['Option', 'Effect', 'Watch out for'], [
    ['<code>set -e</code> (errexit)', 'exit as soon as a simple command fails', 'ignored inside if, while and until tests, in && and || lists except the last command, and after !'],
    ['<code>set -u</code> (nounset)', 'using a variable that was never set is an error, and the script exits', 'use ${VAR:-} for variables that may be missing, such as optional settings'],
    ['<code>set -o pipefail</code>', 'a pipeline fails when any part fails, not only the last', 'grep finding nothing in the middle of a pipe now counts as a failure'],
    ['<code>set -euo pipefail</code>', 'all three at once, usually the second line of a script', 'it is a safety net, not a replacement for checking errors yourself']])}
<p><code>set -e</code>: stop as soon as a command fails. <code>set -u</code>: stop if a variable is used that nobody has ever set, for this is nearly always a typing error. <code>set -o pipefail</code>: a chain counts as failed if any member has failed, and not only the last. Together they stand as <code>set -euo pipefail</code> in the second line of the script.</p>
{play('lx-errexit')}
<p>In the animation you can switch each one on and off and see at which line the script stops, or runs on although it should not. Do this before you read on. Look out especially for the cases in which <code>-e</code> is switched on and still nothing happens.</p>
{run('What set -e and friends really do', """cat > strict.sh <<'EOF'
#!/bin/bash
set -euo pipefail
echo "start"
if grep -q pizza fruits.txt; then echo "pizza"; else echo "no pizza, still running"; fi
grep -q pizza fruits.txt || echo "handled with ||"
count=$(grep -c apple fruits.txt)
echo "apples: $count"
grep pizza fruits.txt | sort
echo "never printed"
EOF
bash strict.sh; echo "exit status $?"
printf 'set -u\\necho "name is ${NAME:-unknown}"\\necho "home is $HOEM"\\necho "never"\\n' > typo.sh
bash typo.sh; echo "exit status $?"
printf 'set -e\\nn=0\\n(( n++ ))\\necho "n=$n"\\n' > gotcha.sh
bash gotcha.sh; echo "exit status $?"
printf 'set -e\\nn=0\\n(( ++n ))\\necho "n=$n"\\n' > fixed.sh
bash fixed.sh""", note='The failing test inside if and the failure before || did not stop the script. With pipefail the grep that found nothing made the pipeline fail, so set -e stopped it. set -u caught the typo HOEM, while ${NAME:-unknown} supplied a default. (( n++ )) returns the old value 0, which counts as a failure, but (( ++n )) returns 1 and passes.')}
<p>Let us take the first script apart. grep finds no pizza and fails. But it stands after an <code>if</code>, and there a failure is an answer and not an accident. So it goes on. The same after <code>||</code>: whoever writes &ldquo;or else do this&rdquo; has already thought of the failure. Only the last grep, in a pipe and with nobody to look after it, brings the script to a stop. &ldquo;never printed&rdquo; is never printed.</p>
<p>The second shows <code>set -u</code>. Somebody typed <code>$HOEM</code> instead of <code>$HOME</code>. Without the switch that would be an empty text, and the script would go on working with an empty path. You know what <code>rm -rf "$HOEM/"*</code> would be then.</p>
<p>The third is the famous trap. <code>(( n++ ))</code> with n equal to 0 gives the old value, 0, and zero counts as &ldquo;false&rdquo; with these brackets. So the script stops, although nothing at all was wrong. With <code>(( ++n ))</code> or simply <code>n=$(( n + 1 ))</code> it does not happen. You will run into this one day, and then perhaps you will remember it.</p>
{note('set -e is ignored in a function called from a condition such as if myfunc or myfunc || ..., for the whole function body. Check important steps explicitly with || die "...".', 'warn')}
<h3>A safety net and not a floor</h3>
<p>There are people who say that you should not use <code>set -e</code> at all, since it has too many exceptions. There are others who say that every script without it is irresponsible. Both have good reasons. The sensible way lies in the middle. Switch it on, as a net for what you have not thought of. And for the steps that really matter say yourself what is to happen if they fail: <code>cp "$a" "$b" || die "backup of $a failed"</code>. A net is there for the case in which you fall. It is not for walking on.</p>
''', kw=['set -e', 'errexit', 'set -u', 'nounset', 'pipefail', 'set -euo pipefail', 'strict mode', 'unbound variable', 'errexit exceptions', '(( n++ )) gotcha'])

K.lesson('trap', 'Cleaning up with trap and temporary files', f'''
<h3>The last one switches off the light</h3>
<p>After a meeting in the parish hall somebody has to stack the chairs, close the window and switch off the light. If the meeting ends as planned, that is no problem. But if the fire alarm goes off in the middle, everybody runs out, and the window stays open all night.</p>
<p>A script also leaves things standing about: a temporary file, a half finished download, a sign saying &ldquo;I am working at the moment&rdquo;. As long as it gets to the end, it can clear them away in the last line. But what if it stops halfway, because of an error, because of Ctrl+C, because of the red cord that you have just put in?</p>
<p>With <code>trap</code> you make an agreement beforehand: &ldquo;However this ends, before you go do that.&rdquo;</p>
{cmdtable([
    ("trap 'cmds' EXIT", 'Run cmds when the script ends, however it ends', "trap 'rm -rf \"$tmpdir\"' EXIT"),
    ("trap 'cmds' ERR", 'Run cmds after any failing command (same rules as set -e)', "trap 'echo \"failed at line $LINENO\"' ERR"),
    ("trap 'cmds' INT TERM", 'Catch Ctrl+C (INT) and kill (TERM)', "trap 'echo stopping; exit 130' INT"),
    ("trap '' INT", 'Ignore a signal', "trap '' HUP"),
    ('trap - INT', 'Back to the default action', 'trap - INT'),
    ('mktemp, mktemp -d', 'Create a unique temporary file or folder that only you can read', 'tmp=$(mktemp) && trap \'rm -f "$tmp"\' EXIT')])}
<p><code>EXIT</code> is the most important word in it. It applies to every ending, the good one, the bad one and the interrupted one. You put the trap directly after the line in which you create something, and not at the end of the script. Whoever opens the window thinks at once of closing it.</p>
{run('A script that always cleans up', """cat > tidy.sh <<'EOF'
#!/bin/bash
set -euo pipefail
workdir=$(mktemp -d)
cleanup() { rm -rf -- "$workdir"; echo "cleanup: removed the temp folder" >&2; }
trap cleanup EXIT
trap 'echo "error on line $LINENO: $BASH_COMMAND" >&2' ERR
echo "working in a private folder: $(stat -c %A "$workdir")"
sort fruits.txt > "$workdir/sorted"
uniq -c "$workdir/sorted" | sort -rn | head -2
cp "$workdir/sorted" /root/sorted.txt
echo "not reached"
EOF
bash tidy.sh; echo "exit status $?"
cat > stop.sh <<'EOF'
#!/bin/bash
trap 'echo "caught Ctrl+C (INT), saving state"; exit 130' INT
trap 'echo "goodbye from EXIT"' EXIT
echo "working"
kill -INT $$
echo "never printed"
EOF
bash stop.sh; echo "exit status $?\"""", note='mktemp -d made a folder only the owner can open (drwx------). The cp to /root failed, so the ERR trap printed the line number and the failing command, set -e stopped the script, and the EXIT trap still removed the temporary folder. The second script sent itself SIGINT, as Ctrl+C would, and the INT trap ran before EXIT. 130 is 128 plus 2, the number of SIGINT.')}
<p>Follow what happens. <code>mktemp -d</code> creates a folder with a random name that only you can open. <code>trap cleanup EXIT</code> makes the agreement. Then work is done. The copy to <code>/root</code> fails, since an ordinary user may not go there. Now three things happen one after another. The ERR trap reports the line number and the command. <code>set -e</code> stops the script. And the EXIT trap clears up. &ldquo;not reached&rdquo; is not reached. And in the temporary folder there is nothing left over.</p>
<p>A message such as <code>error on line 10: cp ...</code> is worth its weight in gold if you read a log the next morning. Without it there stands only &ldquo;Permission denied&rdquo;, and you guess which of the eleven cp it was.</p>
<p>The second script sends itself the signal that Ctrl+C sends. It catches it, saves its state, and says goodbye. Status 130 is 128 plus 2, and you know this sum.</p>
<p>What you cannot catch is <code>kill -9</code>. There nobody clears up any more. That is one more reason not to use it if you do not have to.</p>
{note('Never use a fixed name such as /tmp/myscript.tmp. Another user can create it first, as a symbolic link to one of your files, and your script would overwrite that file. mktemp picks a new random name every time.', 'warn')}
''', kw=['trap', 'EXIT trap', 'ERR trap', 'cleanup', 'mktemp', 'mktemp -d', 'temporary files', 'SIGINT', 'SIGTERM', 'LINENO', 'BASH_COMMAND', 'Ctrl+C in scripts'])

K.lesson('debug', 'Finding bugs: bash -n, set -x and ShellCheck', f'''
<h3>The recipe that you follow with your finger</h3>
<p>If a dish has gone wrong and you do not know why, there is a reliable method. You cook it again, and with every step you say aloud what you are doing, with the finger on the line. &ldquo;200 grams of sugar. I am weighing 200 grams of... that is the salt.&rdquo;</p>
<p>For scripts there is this finger. It is called <code>bash -x</code>.</p>
{cmdtable([
    ('bash -n script.sh', 'Check the syntax without running anything', 'bash -n deploy.sh && echo "syntax ok"'),
    ('bash -x script.sh', 'Run and print every command after expansion', 'bash -x backup.sh 2> trace.log'),
    ('set -x ... set +x', 'Trace only part of a script', 'set -x; risky_step; set +x'),
    ("PS4='+ line $LINENO: '", 'Change the prefix of trace lines, for example to show line numbers', "export PS4='+ ${BASH_SOURCE}:${LINENO}: '"),
    ('shellcheck script.sh', 'A separate program that finds common mistakes without running the script', 'shellcheck -x deploy.sh'),
    ('echo "..." >&2', 'Debug messages to stderr, so they do not mix with real output', 'echo "debug: n=$n" >&2')])}
{run('Syntax checks and traces', """printf 'for f in *.txt; do\\n  echo "$f"\\n' > broken.sh
bash -n broken.sh; echo "status $?"
cat > trace.sh <<'EOF'
total=0
for n in 3 4; do
  total=$(( total + n * n ))
done
[ "$total" -gt 20 ] && echo "big: $total"
EOF
bash -x trace.sh
PS4='+ line $LINENO: ' bash -x trace.sh 2>&1 | head -4""", note='bash -n found the missing done without running a single command. The trace shows each command after expansion, so you see the real numbers that were added. Setting PS4 for one run added the line number to every trace line.')}
<p>Every line with a <code>+</code> in front is a command, printed before it is carried out and after all the values have been put in. Not <code>total + n * n</code> but the number. Not <code>"$file"</code> but what is really in it. In nine cases out of ten you see the mistake as soon as you see the values. You were firmly convinced that there was a path in the variable, and there is nothing in it.</p>
<p><code>bash -n</code> comes before that. It reads the script and checks the grammar, without carrying out anything. The message says &ldquo;line 3: unexpected end of file&rdquo;, and the mistake is in line 1. The loop was never closed. If bash complains about the last line, something is missing further up: a <code>done</code>, a <code>fi</code>, a quotation mark. This is worth knowing, because otherwise you stare at the last line and find nothing.</p>
<p>With <code>PS4</code> you decide what stands in front of every line. With the line number in it the trace becomes a map.</p>
<p>If the script is long, switch the finger on only for the part that you suspect, with <code>set -x</code> before it and <code>set +x</code> after it. And be careful: a password that is in a variable also appears in the trace. Do not post such a trace in a forum without having read it.</p>
{sample('ShellCheck on a risky script (ShellCheck is a separate program, install it with apt install shellcheck)', """cat -n clean.sh
shellcheck clean.sh""", out="""     1	#!/bin/bash
     2	dir=$1
     3	cd $dir
     4	rm -rf $dir/cache

In clean.sh line 3:
cd $dir
^-----^ SC2164 (warning): Use 'cd ... || exit' or 'cd ... || return' in case cd fails.
   ^--^ SC2086 (info): Double quote to prevent globbing and word splitting.

In clean.sh line 4:
rm -rf $dir/cache
       ^--^ SC2086 (info): Double quote to prevent globbing and word splitting.

For more information:
  https://www.shellcheck.net/wiki/SC2164 -- Use 'cd ... || exit' or 'cd ... ...
  https://www.shellcheck.net/wiki/SC2086 -- Double quote to prevent globbing ...""", note='Each finding has a code you can look up on the ShellCheck wiki. Fixing both gives cd -- "$dir" || exit 1 and rm -rf -- "$dir/cache". With an empty $1, the original would have run rm -rf /cache.')}
<p>ShellCheck finds mistakes before they happen. Look at the small script with four lines. ShellCheck complains about three places in it, and all three are right. If nothing is given, <code>$dir</code> is empty, and in the last line it says <code>rm -rf /cache</code>. The two corrections cost twelve characters. Make it a habit to run it over every script. In many editors it is built in and underlines the places while you type, like a spelling checker.</p>
<h3>When nothing helps</h3>
<p>Three questions that have solved more riddles than any tool. What has changed? Yesterday it worked. What is different here from there? At my place it works, at yours it does not. Another version, another user, another folder. And: what am I taking for granted? The mistake is nearly always in the line that you did not check because it is certainly right.</p>
''', kw=['bash -n', 'syntax check', 'bash -x', 'set -x', 'xtrace', 'PS4', 'debugging scripts', 'ShellCheck', 'SC2086', 'SC2164', 'trace with line numbers'])

K.lesson('defend', 'Defensive habits for scripts that run unattended', f'''
<h3>The habits of a mountain guide</h3>
<p>An experienced mountain guide does not do anything spectacular. She ties the double knot, although the single one would hold. She looks at the weather, although the sun is shining. She counts the group at every rest, although nobody has got lost yet. None of it is difficult. She simply does it every time.</p>
<p>A script that runs at night without supervision needs habits like these.</p>
{table(['Habit', 'Example', 'Why'], [
    ['Quote every expansion', '<code>rm -- "$file"</code>', 'spaces and wildcards in data cannot change the command'],
    ['End options with --', '<code>cp -- "$src" "$dst"</code>', 'a file called -rf is not read as an option'],
    ['Check tools exist', '<code>command -v jq >/dev/null || die "jq is needed"</code>', 'fail early with a clear message'],
    ['Constants are readonly', '<code>readonly BACKUP_DIR=/srv/backup</code>', 'a later line cannot change them by mistake'],
    ['Private files', '<code>umask 077</code>', 'new files are readable only by you'],
    ['One run at a time', '<code>flock -n /tmp/job.lock ./job.sh</code>', 'a second copy started by cron exits instead of clashing'],
    ['Dry run first', '<code>run() { if (( DRY )); then echo "would run: $*"; else "$@"; fi; }</code>', 'see what would happen before it happens'],
    ['Idempotent steps', '<code>mkdir -p</code>, <code>ln -sfn</code>, <code>grep -q ... || echo ... >> file</code>', 'running the script twice gives the same result']])}
{run('Defensive building blocks', """need() { command -v "$1" >/dev/null || { echo "missing tool: $1" >&2; return 1; }; }
need sort && echo "sort is at $(command -v sort)"
need jq-does-not-exist; echo "status $?"
readonly LIMIT=3
LIMIT=10
echo "LIMIT is still $LIMIT"
touch -- -rf
ls -- -rf && rm -- -rf && echo "removed the file called -rf"
bash -c 'umask 077; touch private.txt; stat -c "%A %n" private.txt'
DRY=1
run() { if (( DRY )); then echo "would run: $*"; else "$@"; fi; }
run rm -rf /srv/old-releases
grep -q '^export EDITOR=' .bashrc || echo 'export EDITOR=nano' >> .bashrc
grep -q '^export EDITOR=' .bashrc || echo 'export EDITOR=nano' >> .bashrc
grep -c '^export EDITOR=' .bashrc
flock -n /tmp/demo.lock echo "got the lock and ran the job\"""", note='command -v answered without running anything. The readonly variable refused the change. With -- the file named -rf was treated as a name, not as options. umask 077 in a child bash made a file only the owner can read, without changing the umask of this shell. The dry run printed the dangerous command instead of running it. The grep or echo line added the setting once, even though it ran twice.')}
<p>A few of these deserve a sentence more.</p>
<p>Two dashes. Somebody, by mistake or out of mischief, creates a file with the name <code>-rf</code>. If you then write <code>rm *</code>, the shell puts the names in, and rm sees an option. With <code>rm -- *</code> the options are over, and it is only a name. In the box you see it with exactly this file.</p>
<p>Check the tools first. If your script needs <code>jq</code>, ask for it right at the beginning. Otherwise it fails after twenty minutes in the last step, and everything before it was in vain.</p>
<p>A dress rehearsal. The function <code>run</code> is only one line long. If DRY is set, it only says what it would do. Whoever has it built in can show a script to a colleague and say: look, this is what it will do tonight.</p>
<p>Doing it twice does no harm. The last but one example writes a line into a file, but only if it is not there yet. If the script is run three times, the line is there once. <code>mkdir -p</code> instead of <code>mkdir</code> is the same idea. A script of this kind can simply be started again if it broke off halfway. You do not have to work out how far it had got.</p>
<p>Only one at a time. Your script starts every ten minutes. One day it takes twelve. Now two are running, both writing into the same file. After an hour there are six. With <code>flock</code> the second sees that the room is occupied and leaves.</p>
{lab('Make a script safe', [
    ('Turn on the three strict options in one set command.', 'set -euo pipefail', [{'cmd': r'set\s+-euo\s+pipefail|set\s+-eu\s+-o\s+pipefail'}]),
    ('Turn the strict options off again, so the practice shell stays usable.', 'set +euo pipefail', [{'cmd': r'set\s+\+'}]),
    ('Create a temporary folder with mktemp and keep its path in the variable tmp.', 'tmp=$(mktemp -d)', [{'cmd': r'mktemp\s+-d'}, {'envre': ['tmp', '^/tmp/tmp\\.']}]),
    ('Register a trap that removes "$tmp" when the shell exits.', 'trap \'rm -rf "$tmp"\' EXIT', [{'cmd': r'^\s*trap\b.*EXIT'}]),
    ('Check the syntax of the file notes.txt as a script with bash -n.', 'bash -n notes.txt', [{'cmd': r'bash\s+-n'}]),
    ('Print where the sort command lives, using command -v.', 'command -v sort', [{'out': '^/usr/bin/sort$'}]),
    ('Make LIMIT a readonly variable with the value 5.', 'readonly LIMIT=5', [{'env': ['LIMIT', '5']}])])}
<h3>A second example: the night on which the pump did not stop</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a nursery garden near Naaldwijk a script controls the watering of the greenhouses. It reads the moisture from a file that the sensors write, and if it is below 40, it opens the valve for ten minutes. It has twelve lines and had run faultlessly for a year.</p>
<p>One evening the disk of the sensor computer is full. The file is still written but is empty. The script reads: nothing. <code>[ $moisture -lt 40 ]</code> becomes <code>[ -lt 40 ]</code>, produces an error message, and because there is no cord, it goes on. The next line opens the valve. The line after that waits, and then closes it. So far no harm has been done. But since cron starts it every five minutes, and the waiting takes ten, a second one opens it while the first is closing it. In the morning greenhouse four is under water.</p>
<p>Femke, who repairs it, does not change the idea but only the edges. <code>set -euo pipefail</code> at the top. After the reading, a check: <code>[[ $moisture =~ ^[0-9]+$ ]] || die "no valid value: '$moisture'"</code>. If it is not a number, nothing is opened, and a message goes to her phone. <code>trap close_valve EXIT</code> directly after the opening, so that the valve closes no matter how the script ends. And <code>flock</code> in the cron line, so that there are never two.</p>
<p>Four lines. Not one of them has anything to do with watering. They are all about what happens if something is not as it was imagined. In good scripts that is often half of the text.</p>
''', kw=['defensive scripting', 'command -v', 'readonly', 'umask 077', 'flock', 'lock file', 'dry run', 'idempotent', 'end of options --', 'unattended scripts'])

K.lesson('levels', 'Robust scripts from school to research', f'''
<h3>What &ldquo;robust&rdquo; really means</h3>
<p>A robust script is not one in which nothing ever goes wrong. It is one in which it is clear what happens when something goes wrong. It stops at a point at which stopping does no harm. It says what was wrong in such a way that a tired person understands it. It leaves nothing lying about. And it can be started again.</p>
<p>Write important results first into a temporary file and rename it only when it is finished. Renaming within a disk happens in a single step, there is no halfway. Whoever reads the file sees either the old version or the new one, and never half a page. It is like the changing of a poster: you do not paint over it while people are reading it. You hang up the new one in one go.</p>
{ladder(
    '<p>A good script stops when something goes wrong, tells you where, and tidies up after itself. set -euo pipefail stops it, trap cleans up, and bash -x and ShellCheck help you find mistakes.</p>',
    '<p>errexit is skipped in conditions, in && and || lists except the last command, after !, and in all commands of a function called from a condition. A command substitution inside a local declaration hides its status, since local itself succeeds, so write local x and then x=$(cmd). The EXIT trap runs once when the shell ends, and ERR follows the same rules as errexit.</p>',
    '<p>Subshells and command substitutions do not inherit the ERR trap unless set -E (errtrace) is on, and set -T does the same for DEBUG and RETURN. inherit_errexit (shopt, bash 4.4) makes $( ) inherit set -e. Signals interrupt a foreground external command only after it exits, so long-running tools should be started in the background and waited for if a script must react quickly. PIPESTATUS gives the status of every part of the last pipeline.</p>',
    '<p>Many experts argue that set -e is unreliable because of its many exceptions (see the BashFAQ entry 105 on Greg’s Wiki), and prefer explicit checks with || die. Static analysis research on shell scripts, including work behind ShellCheck and the NL2Bash and Smoosh projects, shows that error handling and quoting dominate real bugs. Configuration management tools such as Ansible encode the idea of idempotent steps directly, so that running a task twice is always safe.</p>')}
{scene('the backup that deleted itself', '<p>A nightly job ran <code>cd $BACKUP_DIR; rm -rf *</code> to empty a staging folder. One night BACKUP_DIR was empty after a config change, cd went to the home folder, and the job deleted it. The rewrite starts with <code>set -euo pipefail</code>, reads <code>: "${BACKUP_DIR:?is not set}"</code>, runs <code>cd -- "$BACKUP_DIR" || exit 1</code>, uses <code>flock</code> so two runs never overlap, and logs every step through an ERR trap. ShellCheck now runs in CI and flagged three other scripts with the same pattern.</p>')}
<p>Read the story slowly once more. The mistake was one empty variable. In front of it there were four places at which it could have been caught: the quotation marks, <code>set -u</code>, the check whether <code>cd</code> worked, and a tool that reads the script beforehand. Each on its own would have been enough. This is the reason for having several belts. Not because each of them is weak, but because each time a different one is the one that somebody has forgotten.</p>
<h3>A wrong belief: my script is too small for that</h3>
<p>The scripts that do the greatest damage usually have fewer than ten lines. With a large one people are careful, others look at it, it is tested. The small one with the <code>rm</code> in it was &ldquo;only quickly written&rdquo;. It then runs for three years. You do not need everything from this chapter in every script. But the second line with <code>set -euo pipefail</code>, quotation marks, and a check of everything on the strength of which something is deleted, that costs less than a minute, and it should be as natural as fastening the seat belt for the trip to the baker&rsquo;s.</p>
<h3>What you should take with you</h3>
<ul><li><code>set -euo pipefail</code> in the second line. It is a net and does not replace checks of your own.</li><li><code>trap cleanup EXIT</code> directly after you have created something. It applies to every kind of ending.</li><li><code>mktemp</code> for temporary files, never a fixed name in <code>/tmp</code>.</li><li><code>bash -n</code> checks the grammar, <code>bash -x</code> shows every line with its values, ShellCheck finds the typical mistakes.</li><li><code>flock</code> against two at once, <code>--</code> against strange names, a rehearsal before the performance.</li><li>Check input before you act on it, and in case of doubt do the harmless thing.</li></ul>
<p>Something for today: take a script of yours and make it fail on purpose. Give it a file that does not exist. An empty one. Take away its right to write. Press Ctrl+C in the middle. Each time write down what it says and what it leaves lying around. You are now the tired person who reads the log at six in the morning. Be kind to them.</p>
''', kw=['errexit exceptions', 'local hides status', 'set -E', 'errtrace', 'inherit_errexit', 'PIPESTATUS', 'BashFAQ 105', 'explicit error checks', 'Ansible idempotence'])

K.quiz('e', 'Which option stops a script when a command fails?', ['set -x', 'set -e', 'set -n', 'set -v'], 1, 'e for error.', 'set -e is errexit.')
K.quiz('e', 'Which option makes an unset variable an error?', ['set -u', 'set -e', 'set -f', 'set -o noclobber'], 0, 'u for unset.', 'set -u is nounset.')
K.quiz('e', 'Which command checks a script for syntax errors without running it?', ['bash -x', 'bash -n', 'bash -e', 'bash -c'], 1, 'n for no execution.', 'bash -n only parses.')
K.quiz('e', 'Which command makes a unique temporary file?', ['touch /tmp/tmp', 'mktemp', 'tmpfile', 'mkdir /tmp'], 1, 'Make temp.', 'mktemp creates a new file with a random name.')
K.quiz('m', 'With set -e, does <code>if grep -q x file; then ...</code> stop the script when grep finds nothing?', ['Yes', 'No, a failing test of if is allowed', 'Only with pipefail', 'Only with set -u'], 1, 'Conditions are decisions.', 'set -e ignores failures in if tests.')
K.quiz('m', 'What does set -o pipefail change?', ['Pipes run faster', 'A pipeline fails when any part fails', 'Pipes are disabled', 'Only the first command counts'], 1, 'Any part.', 'Without it, only the last command counts.')
K.quiz('m', 'Which trap runs however the script ends?', ['trap ... ERR', 'trap ... EXIT', 'trap ... INT', 'trap ... DEBUG'], 1, 'The end.', 'EXIT runs on every exit.')
K.quiz('m', 'set -e and n=0. Why does (( n++ )) stop the script?', ['n++ is a syntax error', 'It evaluates to the old value 0, which means status 1', 'n is read only', 'It does not stop it'], 1, 'Zero is false.', 'An arithmetic result of 0 gives status 1.')
K.quiz('m', 'Which variable holds the line number inside an ERR trap?', ['$LINE', '$LINENO', '$BASH_LINE', '$NR'], 1, 'Line number.', 'LINENO is the current line.')
K.quiz('h', 'Why can local x=$(failing_cmd) hide an error?', ['local cannot hold output', 'The status is that of local, which succeeds', 'x is global', 'It does not hide it'], 1, 'local succeeds.', 'Split it: local x, then x=$(cmd).')
K.quiz('h', 'ShellCheck reports SC2086 on rm -rf $dir/cache. What is the fix?', ['Use rm -r', 'Quote it: rm -rf -- "$dir/cache"', 'Use sudo', 'Add set -x'], 1, 'Quotes.', 'SC2086 asks for double quotes.')
K.quiz('h', 'A script ends by SIGINT after its INT trap calls exit 130. What does $? show in the caller?', ['0', '2', '130', '1'], 2, 'The trap’s exit.', 'The trap exited with 130.')
K.quiz('x', 'Which option makes subshells and $( ) inherit the ERR trap?', ['set -T', 'set -E', 'set -u', 'shopt -s lastpipe'], 1, 'errtrace.', 'set -E is errtrace.')

K.calc('e', 'A script is stopped by SIGTERM (signal 15) with no trap. What exit status does the caller see?', '143', '128 plus the signal.', ['Deaths by signal add 128.', '128 + 15.', eq('143')], check=143)
K.calc('e', 'mktemp -d makes a folder with mode 700. Who may enter it, apart from root?', '1', 'Only the owner.', ['7 for the owner, 0 for group and others.', 'Only the owner.', eq('1 user')], check=1)
K.calc('m', 'With umask 077, what mode does a new file get (files start from 666)?', '600', 'Remove the umask bits.', ['666 with 077 removed.', 'Owner keeps 6, group and others get 0.', eq('600')], check=600)
K.calc('m', 'false | true | false. Without pipefail, what is $?', '1', 'The last command.', ['Only the last part counts.', 'The last part is false.', eq('status 1')], check=1)
K.calc('m', 'true | false | true. With pipefail, what is $?', '1', 'Any failure counts.', ['pipefail gives the last non-zero status.', 'false gave 1.', eq('status 1')], check=1)
K.calc('h', 'A loop with set -e runs (( i++ )) for i from 0. On which pass does the script stop (count from 1)?', '1', 'The first value is 0.', ['On pass 1, i is 0.', 'i++ gives 0, status 1.', eq('pass 1')], check=1)

K.must('Strict mode', 'set -euo pipefail near the top. -e stops on failures, -u on unset variables, pipefail on any failing pipe part.')
K.must('Exceptions', 'set -e ignores if, while and until tests, && and || lists except the last command, and ! commands. (( n++ )) from 0 fails.')
K.must('trap', "trap cleanup EXIT for tidying up, trap '...' ERR with $LINENO and $BASH_COMMAND, INT and TERM for Ctrl+C and kill.")
K.must('Temporary files', 'tmp=$(mktemp) or $(mktemp -d), then trap \'rm -rf -- "$tmp"\' EXIT. Never fixed names in /tmp.')
K.must('Debugging', 'bash -n checks syntax, bash -x or set -x traces, PS4 sets the trace prefix, ShellCheck finds common mistakes.')

T = K.topic(
    slug='robust-scripts', topic='robust-scripts',
    step=(4, 'Robust and scheduled scripts', 'lx-script-4', 'Write scripts that fail safely, clean up after themselves, are easy to debug, and run on a schedule with cron, at and systemd timers.', 'Advanced'),
    title='Robust scripts: errors, traps and debugging', short='Robust scripts', badge='4.1', minutes=55, added='2026-11-23',
    lead='Make scripts stop on errors with set -euo pipefail and know its exceptions, clean up with trap and mktemp, find bugs with bash -n, set -x and ShellCheck, and add defensive habits for unattended runs.',
    desc='set -e, set -u and pipefail with the exact errexit exceptions, the (( n++ )) gotcha, trap on EXIT, ERR, INT and TERM, mktemp and cleanup functions, LINENO and BASH_COMMAND, signals sent to the script itself, bash -n, bash -x and PS4, ShellCheck codes SC2086 and SC2164, command -v, readonly, umask 077, the -- marker, flock locks, dry runs and idempotent steps.',
    summary='set -euo pipefail, trap and mktemp, bash -n, set -x and ShellCheck, defensive habits.',
    keywords=['set -e', 'set -u', 'pipefail', 'trap', 'EXIT', 'ERR', 'mktemp', 'bash -x', 'bash -n', 'ShellCheck', 'flock', 'idempotent'],
    recap='<p>set -euo pipefail stops a script on failures, unset variables and failing pipes, with exceptions for conditions and lists. trap cleanup EXIT and mktemp keep things tidy, bash -n, set -x and ShellCheck find bugs, and quoting, --, readonly, umask and flock protect unattended runs.</p>')
