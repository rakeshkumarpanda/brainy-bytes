# Foundations 1.2: terminal, console and shell, the prompt, the shape of a command, builtins and PATH, history,
# completion and keyboard shortcuts. Sources: bash(1) manual (GNU Bash 5.2), type and history builtins, readline(3)
# default key bindings, POSIX Shell Command Language, Apple support note on zsh as default shell (macOS 10.15).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('terminal', 'Terminal, console and shell are three different things', f'''
<h3>The counter, the glass and the clerk</h3>
<p>Think of an old post office. There is a counter with a pane of glass and a small opening. You speak through the opening. Behind the glass sits a clerk who listens, understands, and gets things moving. If you say something that makes no sense, it is not the glass that shakes its head.</p>
<p>With the black window on the computer there are the same two parts, and hardly any beginner is told so. The window itself is the terminal. It is the glass. It shows letters and passes on what you type, and it understands nothing at all. The program that listens behind it is the shell. It is the clerk. It reads your line, works out what you mean, starts the right program, and gives you the answer.</p>
{table(['Word', 'What it really is', 'Examples'], [
    ['<b>Terminal</b> (terminal emulator)', 'The window that shows text and sends your key presses. It does not understand commands at all.', 'GNOME Terminal, Konsole, macOS Terminal, Windows Terminal, iTerm2'],
    ['<b>Shell</b>', 'The program inside the terminal that reads your command, understands it and starts other programs.', 'bash, zsh, sh (dash on Ubuntu), fish'],
    ['<b>Console</b>', 'The screen and keyboard plugged straight into the machine, or the text screens you reach with Ctrl Alt F3 on many Linux desktops.', 'A server room monitor, a virtual console tty3'],
    ['<b>Command line</b> (CLI)', 'The general idea of working by typing text commands, instead of clicking.', 'Everything in this subject']])}
<p>This distinction is useful as soon as something annoys you. The letters are too small, the colour is unpleasant, copying does not work: that is the glass, so look in the settings of the terminal. A command is not found, a history is missing, a shortcut behaves differently: that is the clerk, so look at the shell.</p>
<p>The word terminal comes from a time when it was a piece of furniture. In the 1970s one big computer stood in a room with cooling, and from it cables ran to many tables. On each stood a machine with a keyboard and a roll of paper. It was the end of the line, hence the name. Such a machine was called a teletypewriter, abbreviated to tty. The machines have been in museums for a long time. The three letters have remained, and you will meet them again and again in Linux.</p>
<p>The name bash is a small joke. The first shell of Unix was written by Ken Thompson himself. In 1979 Stephen Bourne wrote a much better one, and for ten years everybody called it the Bourne shell. When Brian Fox wrote a free one for the GNU project in 1989, he called it Bourne Again SHell. Read aloud it sounds like &ldquo;born again&rdquo;.</p>
<p>You can change the clerk too. The most common shell on Linux is called bash. On a Mac it is zsh. They understand almost the same language, with small differences in dialect.</p>
{note('bash (the Bourne Again SHell) is the default shell on most Linux distributions. macOS switched its default to zsh with macOS Catalina in 2019. The commands in this subject work in both, and scripts are written for bash.', 'tip')}
''', kw=['terminal', 'terminal emulator', 'shell', 'console', 'tty', 'bash', 'zsh', 'dash', 'CLI'])

K.lesson('prompt', 'Reading the prompt', f'''
<h3>The name plate on the door</h3>
<p>If you visit somebody in a big office building, you look at the name plate before you begin to speak. It tells you in which room you are and who is sitting there. Whoever skips this explains the problem with their heating to the tax department for ten minutes.</p>
<p>The shell has such a name plate. It is called the prompt, and it is shown before each of your commands. Many beginners take it for decoration and look past it. But it answers the three most important questions before you have asked them.</p>
{table(['Part', 'Example', 'Meaning'], [
    ['User name', '<code>learner</code>', 'Who you are logged in as'],
    ['@ and host name', '<code>@brainy</code>', 'The name of the computer, useful when you are logged in to several'],
    ['Colon and folder', '<code>:~/logs</code>', 'The folder you are in. ~ is short for your home folder'],
    ['Last sign', '<code>$</code> or <code>#</code>', '$ for an ordinary user, # for root, the all powerful administrator']])}
<p>So <code>learner@brainy:~/logs$</code> is a complete sentence: you are the user learner, on the computer brainy, in the folder logs in your home folder, and you are an ordinary user. The wave <code>~</code> is an abbreviation for your home folder and saves an enormous amount of typing.</p>
<p>The most important character is the smallest one, right at the end. A <code>$</code> stands for an ordinary user. A <code>#</code> stands for root, the administrator who is allowed to do everything. With <code>$</code> Linux will stop you if you want to delete something important. With <code>#</code> nobody stops you. Get into the habit of looking at this one character before you press Enter.</p>
{run('Find the facts the prompt shows', '''whoami
hostname
pwd
echo "$HOME"''', note='The host name here is the name of the machine that built this page.')}
<p>The four commands ask for the same facts one by one. If you are ever in a shell whose prompt shows only a bare <code>$</code>, these four are your torch.</p>
<p>By the way, the text of the prompt is only a setting. It stands in a variable called <code>PS1</code>. In it <code>\\u</code> stands for the user, <code>\\h</code> for the computer, <code>\\w</code> for the folder, and <code>\\$</code> becomes <code>#</code> for root and <code>$</code> for everybody else.</p>
{note('Seeing # instead of $ means you are root. Every command you type can change or delete anything on the system. Slow down, and leave root as soon as you have finished.', 'warn')}
{note('When you copy commands from a web page, do not copy the $ or # at the start. They are the prompt, not part of the command.', 'tip')}
<h3>A second example: the right command on the wrong computer</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a publishing house for maps in Innsbruck Verena looks after two computers. One is called karten-test, and people try things out on it. The other is called karten-live, and the shop runs on it. On a Thursday afternoon she has both open, two black windows side by side, and they look the same.</p>
<p>She wants to empty a folder on the test computer. She types the command, has her finger on Enter, and looks at the beginning of the line by habit. There it says <code>verena@karten-live</code>. She takes her finger away, breathes out, and goes to the other window.</p>
<p>That evening she changes one thing. On the live computer the prompt is now red, on the test computer green. This takes one line in a settings file. She has not become more careful since. She has only made sure that the name plate is bigger.</p>
<p>Many companies do it like this. Nobody is so attentive that they read the same words correctly a hundred times a day. A colour is seen even when you are tired.</p>
''', kw=['prompt', 'PS1', 'root', '$ and #', 'hostname', 'whoami', 'home folder', 'tilde'])

K.lesson('anatomy', 'The shape of every command', f'''
<h3>A sentence with three parts</h3>
<p>If you ask somebody in the kitchen for something, you say: &ldquo;Cut, very finely, the onions.&rdquo; There is a word for what is to be done, a word for how, and a word for what it is to be done to. In every language on earth you can form such sentences.</p>
<p>A command line is built in the same way, and always in this order. First the command: what is to be done. Then the options: how. Then the arguments: with what.</p>
{fxs(fx('Command line', '<code>command  -options  arguments</code>', 'The command is the program to run. Options (flags) change its behaviour and start with - or --. Arguments say what to work on, often file names. Words are separated by spaces.', key=True),
     fx('Short and long options', '<code>ls -l -a</code> = <code>ls -la</code> = <code>ls -l --all</code>', 'Short options are one letter after one dash and can be joined. Long options are whole words after two dashes and cannot be joined.'),
     fx('An option with a value', '<code>head -n 3 notes.txt</code> = <code>head -n3</code> = <code>head --lines=3</code>', 'Some options need a value right after them.'))}
<p>Options begin with a dash, so that the clerk does not mistake them for the onions. There is a short form with one letter and a long one with a whole word. <code>ls -a</code> and <code>ls --all</code> mean the same. For quick typing you take the short form. In a script that somebody else will have to read next year, take the long one.</p>
<p>Short options can be pushed together. <code>ls -l -a</code> becomes <code>ls -la</code>, just as you say &ldquo;finely and quickly&rdquo; in one breath. With long ones this does not work, and that is where the two dashes come from. They say: this is one word, and not several letters.</p>
{play('lx-cmdparts')}
<p>Type a command into the animation and see how it is taken apart. At first leave the suggestion as it is. Then type <code>echo "two words" one</code> and count the arguments. There are two and not three. The quotation marks hold the words together like a rubber band.</p>
{run('One command, three spellings of the same options', '''ls -l -a logs
ls -la logs
ls --all -l logs''')}
<p>Three spellings, three times the same answer. Do not worry about what the columns mean, a whole chapter is devoted to them later. Here only one thing matters: the clerk understands all three.</p>
<p>The space is the most important character on the command line. It separates. Whoever forgets it writes <code>ls-l</code>, and the shell looks for a program with this name. Whoever puts one in too many has two things instead of one. This becomes unpleasant with file names that contain a space.</p>
{run('Quotes keep a name with a space together', '''echo "shopping list" > "my notes.txt"
cat "my notes.txt"
cat my notes.txt''')}
<p>Look at the last command and its answer. You wanted one file with the name <code>my notes.txt</code>. Without quotation marks the shell saw two: <code>my</code> and <code>notes.txt</code>. The first does not exist, and it says so. The second does exist, and it shows it. Half of the answer looked right, and this is exactly why this mistake is so easy to miss. With <code>cat</code> it does no harm. With the command for deleting it would have deleted the wrong file.</p>
''', kw=['command syntax', 'options', 'flags', 'arguments', 'short options', 'long options', 'quotes', 'spaces in names'])

K.lesson('findcmd', 'Where commands come from: builtins, PATH and type', f'''
<h3>Where the clerk looks</h3>
<p>You say to the clerk: &ldquo;Please get me the Kowalski form.&rdquo; He looks in four places, always in the same order. First on the little note that you yourself gave him, on which it says &ldquo;When I say Kowalski, I mean form 27&rdquo;. Then in his notebook with the procedures he has learned. Then he thinks about whether he can do it himself from memory. And only then does he get up and go along the row of cupboards, from left to right, until he finds it.</p>
<p>The shell does it exactly like this. The note is called an alias. The procedure is a function. What it can do from memory is a builtin. And the row of cupboards is called PATH, a list of folders in which programs lie.</p>
{run('Ask the shell what a name means', '''type cd
type ls
type -a echo
echo "$PATH"
which ls''', note='cd has to be a builtin: a separate program could only change its own folder, not the shell\'s. echo exists both as a builtin and as a program, and the builtin wins.')}
<p>With <code>type</code> you ask where something comes from. <code>cd</code> can be done by the shell itself. <code>ls</code> is a program that lies in a cupboard, namely in <code>/usr/bin</code>. And <code>echo</code> even exists twice. The clerk takes the one from memory, because he thinks before he gets up.</p>
<p>In the output of <code>echo "$PATH"</code> you see the row of cupboards, separated by colons. If a program lies in none of them, the answer is <code>command not found</code>. That does not necessarily mean that it does not exist on the computer. It only means that it is not in any of these cupboards.</p>
{cmdtable([
    ('type NAME', 'Says whether NAME is an alias, function, builtin or a file, and where', 'type ls'),
    ('type -a NAME', 'Lists every match, in the order the shell would try them', 'type -a echo'),
    ('which NAME', 'Prints the path of the program file found in PATH', 'which python3'),
    ('echo $PATH', 'Shows the folders searched for programs, separated by colons', 'echo $PATH'),
    ('command -v NAME', 'POSIX way to test if a command exists, useful in scripts', 'command -v git')])}
{note('If you get "command not found", either the program is not installed, the name is misspelled, or its folder is not in PATH. To run a program in the current folder you must write ./name, because the current folder is not in PATH on purpose.', 'warn')}
<p>Why does <code>cd</code> have to be a builtin at all? A program that is started is a separate being with its own idea of where it is. If it goes into another folder, only it has gone. When it finishes, you are still standing where you were. It is as if you sent somebody to the station and wondered afterwards why you were not at the station yourself. So the shell must take this step with its own feet.</p>
{deep('Why the current folder is not in PATH', '<p>If . were in PATH, someone could leave a file called ls in a shared folder like /tmp. The next person to type ls there would run that file instead of the real ls, with their own rights. Leaving . out of PATH and typing ./script makes it explicit that you are running something from here.</p>')}
''', kw=['builtin', 'PATH', 'type', 'which', 'command -v', 'command not found', 'alias', 'function', './'])

K.lesson('keys', 'History, Tab completion and shortcuts that save hours', f'''
<h3>The card player&rsquo;s hands</h3>
<p>If you watch somebody who has worked with the shell for ten years, it looks as if they type at an incredible speed. In fact they type very little. They press a letter or two, then Tab, then the arrow key twice, then Enter. Most of what is on the screen was not written by them at all.</p>
<p>If you learn only three of the following keys today, take the first three rows.</p>
{table(['Keys', 'What they do'], [
    ['<b>Tab</b>', 'Completes a command or file name. Press it twice to list every choice when there is more than one.'],
    ['<b>Up</b> and <b>Down</b>', 'Walk back and forward through commands you typed before'],
    ['<b>Ctrl R</b>', 'Search your history: type a few letters of an old command, press Ctrl R again for older matches, Enter to run it'],
    ['<b>Ctrl C</b>', 'Stop the program that is running now (sends the interrupt signal)'],
    ['<b>Ctrl D</b>', 'End of input. At an empty prompt it closes the shell'],
    ['<b>Ctrl L</b>', 'Clear the screen, the same as the clear command'],
    ['<b>Ctrl A</b> and <b>Ctrl E</b>', 'Jump to the start or the end of the line'],
    ['<b>Ctrl U</b> and <b>Ctrl K</b>', 'Cut from the cursor to the start, or to the end, of the line'],
    ['<b>Ctrl W</b>', 'Delete the word before the cursor'],
    ['<b>!!</b>', 'The whole previous command, for example <code>sudo !!</code> to repeat it as root'],
    ['<b>!$</b>', 'The last word of the previous command, often a file name']])}
<p>Tab is the most valuable. Type the first letters of a name and press it, and the shell completes the rest. If nothing happens, there are several possibilities, and a second press shows them. Tab saves not only time. It is also a check. If the shell completes the name, then the file exists. If it does not complete it, you have mistyped, or you are standing in the wrong folder, and you know this before you press Enter.</p>
<p>The arrow up brings back the last command. If you have made a typing error, nobody types the line again. Arrow up, correct the letter, Enter.</p>
<p>Ctrl R searches the past. Somebody helped you three weeks ago with a long command, and you only remember that the word <code>backup</code> was in it. Press Ctrl R, type <code>back</code>, and there it is.</p>
<p>And then there is Ctrl C, the emergency brake. If something is running and not stopping, or the window is not answering, Ctrl C ends it. A common reason for a window that is not answering is quite harmless: you forgot the second quotation mark, and the shell is politely waiting for the rest.</p>
{run('The history list', '''# history is on by itself in an interactive shell. This box runs as a script, so it switches it on first
set -o history
echo first
echo second
history | tail -n 3''', note='history numbers every command. !N runs number N again. In an interactive bash the list is saved to ~/.bash_history when the shell exits.')}
{lab('Drive the shell like a pro', [
    ('Print the list of commands this shell knows with <code>help</code>.', 'help', [{'cmd': r'^\s*help\b'}]),
    ('Ask what kind of command <code>cd</code> is.', 'type cd', [{'cmd': r'^\s*type\s+cd'}, {'out': 'builtin'}]),
    ('Ask where the program <code>ls</code> lives.', 'which ls', [{'cmd': r'^\s*(which|type)\s+ls'}, {'out': '/usr/bin/ls'}]),
    ('Show the folders the shell searches for programs.', 'echo $PATH', [{'out': '/usr/bin'}]),
    ('List folder contents in long form using the joined options <code>-la</code>.', 'ls -la', [{'cmd': r'ls\s+-(la|al)\b'}]),
    ('Show the commands you typed so far.', 'history', [{'cmd': r'^\s*history'}, {'out': r'^\s+1\s'}]),
    ('Run the previous command again with <code>!!</code>.', '!!', [{'cmd': r'^\s*!!'}])])}
{note('Tab completion is not only for speed. If Tab does not complete a file name, the file is not where you think it is, so you catch the mistake before pressing Enter.', 'tip')}
<p>These keys do not belong to bash alone. They come from a part called Readline, which many programs use for their input line, the database program for PostgreSQL for instance, or Python. So whatever your fingers learn here, they can also do elsewhere. Ctrl A and Ctrl E, for the beginning and the end of the line, come from an old text editor called Emacs. And Ctrl C has worked on Unix since the 1970s.</p>
<h3>A small exercise for the fingers</h3>
<p>Do the following three times in a row in the practice shell. Type <code>cat no</code> and press Tab. Press Enter. Press the arrow up. Press Ctrl A, so that the cursor jumps to the beginning. Delete the word <code>cat</code>, write <code>head</code>, and press Enter. The first time it feels awkward. The third time it takes three seconds. From then on you will find it hard to imagine doing without it.</p>
''', kw=['tab completion', 'history', 'Ctrl R', 'Ctrl C', 'Ctrl D', 'Ctrl L', 'readline', '!!', '!$', 'keyboard shortcuts'])

K.lesson('levels', 'The shell from school to research', f'''
<h3>Talking instead of pointing</h3>
<p>In a foreign country where you do not know the language, you point at things. That gets you a coffee and a bread roll. It becomes difficult when you want to say: &ldquo;Every Tuesday, but only if it is not raining, please two of the ones from yesterday.&rdquo; For this you need words.</p>
<p>Clicking with the mouse is pointing. It is quickly learned, and for many things it is right. The shell is the language. It takes longer until you can order a coffee. But after that you can say things for which there is no picture on any menu: all files older than thirty days, except those from the accounts department, and do it again every night.</p>
<p>There is a second reason, and it has to do with distance. Most Linux computers are somewhere in a hall, without a screen, hundreds of kilometres away. To transmit a complete picture of a desktop over a weak connection is slow. To transmit a line of text is easy, even from a train. In addition, you can put words down in a file and run them again tomorrow. You cannot do that with a movement of the mouse. That is why even Microsoft gave Windows a real Linux shell in 2016, and in 2019 a new terminal as well. Too many people who write programs did not want to work without it.</p>
{ladder(
    '<p>The terminal is a window where you talk to the computer by typing. The shell is the listener inside it. You type a short order, press Enter, and the shell finds the right program, runs it, and shows you the answer.</p>',
    '<p>A shell is a command interpreter and a programming language. It reads a line, splits it into words, performs expansions, looks up the command (alias, function, builtin, PATH), creates a process to run external programs and waits for it, then reports the exit status in $?. bash follows POSIX sh and adds arrays, [[ ]], history and Readline editing.</p>',
    '<p>Under the hood an external command runs through fork() and execve(): the shell clones itself, and the child replaces its program with the one found in PATH, inheriting open file descriptors 0, 1 and 2 connected to the terminal device (a pseudo terminal, /dev/pts/N, managed by the terminal emulator). The kernel tty layer handles line editing in canonical mode and turns Ctrl C into SIGINT for the foreground process group.</p>',
    '<p>Research and engineering topics include shell language semantics and formal specifications of POSIX sh (the Smoosh project, 2020), static analysis of scripts (ShellCheck), safe parallel shell pipelines (PaSh, 2021), new structured shells such as Nushell and PowerShell that pass objects instead of text, and terminal protocols beyond the 1970s VT100 escape codes.</p>')}
{scene('a night shift fix', '<p>A website is slow at 2 am. The on call engineer logs in to a Linux server with SSH, presses Ctrl R to find the command that shows the busiest processes, sees one stuck program, stops it, and the site recovers. No mouse, no desktop, about one minute of typing. This is why the shell is still the main tool for servers.</p>')}
<h3>A wrong belief: one wrong letter and everything is broken</h3>
<p>This fear keeps many people away from the shell. But look at what really happens when you mistype. You write <code>sl</code> instead of <code>ls</code>, and the answer is <code>command not found</code>. That is all. A wrong word is nearly always simply not understood.</p>
<p>There is a small number of commands that can do harm, above all those that delete and overwrite. You will get to know them in this course one at a time, each with its own safety belt. And as an ordinary user, with the <code>$</code> at the end, you can only damage your own things in any case. The caretaker&rsquo;s keys are hanging somewhere else.</p>
<h3>What you should take with you</h3>
<ul><li>The terminal is the window, the shell is the program behind it that understands you.</li><li>The prompt tells you who you are, on which computer, and in which folder. Look at the last character: <code>$</code> or <code>#</code>.</li><li>Command, options, arguments, separated by spaces. Quotation marks hold a name with spaces together.</li><li>The shell looks among aliases, functions, builtins, and then in the folders of PATH from left to right.</li><li>Tab, arrow up, Ctrl R and Ctrl C save you most of the typing.</li></ul>
<p>Something for today: open a real terminal, on your computer or in the practice shell, and use Tab for every single name for ten minutes, even if it is short. Afterwards ask with <code>type</code> where <code>cd</code>, <code>ls</code>, <code>echo</code> and <code>grep</code> come from. If you can explain why one of them had to be a builtin, you have understood the most difficult part of this chapter.</p>
''', kw=['shell language', 'fork exec', 'pseudo terminal', 'pts', 'SIGINT', 'ShellCheck', 'Nushell', 'PowerShell'])

K.quiz('e', 'Which program actually understands the commands you type?', ['The terminal', 'The shell', 'The monitor', 'The keyboard driver'], 1, 'The terminal is only a window.', 'The shell (bash, zsh) reads and runs commands. The terminal just shows text.')
K.quiz('e', 'The prompt ends with #. What does that tell you?', ['You are in a comment', 'You are root', 'The command failed', 'You are offline'], 1, '$ is for ordinary users.', 'A # prompt means the root user, who can change anything.')
K.quiz('e', 'In ls -l notes.txt, what is -l?', ['The command', 'An option', 'An argument', 'A file'], 1, 'It starts with a dash.', 'Options change how a command works. notes.txt is the argument.')
K.quiz('e', 'Which key completes a file name for you?', ['Enter', 'Tab', 'Esc', 'Space'], 1, 'Try it twice for a list.', 'Tab completes names, and pressing it twice lists the choices.')
K.quiz('m', 'Why is cd built into the shell instead of being a separate program?', ['To make it faster', 'A separate program can only change its own folder, not the shell\'s', 'Because it is old', 'Because it needs root'], 1, 'Each process has its own current folder.', 'A child process cannot change its parent\'s working directory, so cd must run inside the shell.')
K.quiz('m', 'You type myscript in the folder that holds it and get "command not found". Why?', ['The file is empty', 'The current folder is not in PATH, so you must type ./myscript', 'Scripts cannot run on Linux', 'You need to reboot'], 1, 'Where does the shell look?', 'Only folders in PATH are searched. ./myscript names the file directly.')
K.quiz('m', 'What does cat my notes.txt try to do?', ['Open "my notes.txt"', 'Open two files: my and notes.txt', 'Create a file', 'Nothing'], 1, 'The shell splits at spaces.', 'Without quotes, the space separates two arguments.')
K.quiz('m', 'Which shortcut searches your command history?', ['Ctrl S', 'Ctrl R', 'Ctrl H', 'Ctrl F'], 1, 'R for reverse search.', 'Ctrl R starts reverse incremental search through history.')
K.quiz('m', 'Which of these are equal to ls -la?', ['ls -l -a', 'ls -l a', 'ls la', 'ls --la'], 0, 'Short options can be joined.', '-la is -l plus -a. ls -l a would list a file called a.')
K.quiz('h', 'type -a echo prints a builtin first and then /usr/bin/echo. Which one runs when you type echo?', ['/usr/bin/echo', 'The builtin', 'Both', 'A random one'], 1, 'The search order.', 'Aliases, functions and builtins come before PATH, so the builtin wins.')
K.quiz('h', 'You just ran cat /var/log/syslog and got Permission denied. Which line repeats it as root most quickly?', ['sudo !!', 'sudo $?', 'root !!', 'su !$'], 0, '!! is the previous command.', 'sudo !! expands to sudo cat /var/log/syslog.')
K.quiz('x', 'What happens inside the shell when you run an external command like ls?', ['The shell reads ls into itself', 'The shell forks a child, the child calls execve() to become ls, and the shell waits for it', 'The kernel types the command', 'The terminal runs ls'], 1, 'Two system calls.', 'fork() makes a copy of the shell, execve() replaces it with the ls program, wait() collects the exit status.')

K.calc('e', 'You need to type a 24 character command 15 times today. Using the Up arrow, each repeat costs 2 key presses (Up and Enter) instead of typing it again plus Enter. How many key presses do you save?', '322', 'Count presses both ways.',
       ['Typing it every time: 15 × (24 + 1) = 375 presses.', 'Type it once (25 presses), then 14 repeats at 2 presses each: 25 + 28 = 53.', eq('375 − 53 = 322 presses saved')], check=15 * 25 - (25 + 14 * 2))
K.calc('e', 'PATH is /usr/local/bin:/usr/bin:/bin. How many folders does the shell search?', '3', 'Count the parts between colons.',
       ['The colon separates folders.', 'Parts: /usr/local/bin, /usr/bin, /bin.', eq('3 folders')], check=3)
K.calc('m', 'PATH is /home/learner/bin:/usr/local/bin:/usr/bin:/bin. A program called tool exists in /usr/bin and in /home/learner/bin. Which position in PATH wins? Give the number, counting from 1.', '1', 'Left to right.',
       ['The shell stops at the first folder that has the program.', '/home/learner/bin is first in the list.', eq('position 1 wins')], check=1)
K.calc('m', 'ls -l -a -h -t uses four separate short options. Joined as one word, how many characters does the option word have, counting the dash?', '5', 'One dash plus four letters.',
       ['Joined form: -laht.', 'One dash and four letters.', eq('1 + 4 = 5 characters')], check=5)
K.calc('m', 'Your history holds 500 commands. HISTSIZE is changed to 1000 and you type 650 more. How many commands are in the list now?', '1000', 'The list keeps at most HISTSIZE entries.',
       ['500 + 650 = 1,150 commands typed.', 'HISTSIZE limits the list to 1,000.', eq('min(1,150, 1,000) = 1,000')], check=min(1150, 1000))
K.calc('h', 'A terminal shows 80 columns and 24 rows, the size of the classic VT100. How many characters fit on one screen?', '1920', 'Columns times rows.',
       ['80 characters per row.', '24 rows.', eq('80 × 24 = 1,920 characters')], check=80 * 24)

K.must('Terminal and shell', 'The terminal is the window. The shell (bash, zsh) reads commands and starts programs.')
K.must('Prompt', 'user@host:folder$. ~ is your home folder. # means root, so be careful.')
K.must('Command shape', 'command -options arguments. Short options join (-la), long options use -- (--all). Quote names with spaces.')
K.must('Finding commands', 'Order: alias, function, builtin, then PATH left to right. type and which tell you. Run local files with ./name.')
K.must('Keys', 'Tab completes, Up and Down walk history, Ctrl R searches it, Ctrl C stops a program, Ctrl L clears, !! repeats.')

T = K.topic(
    slug='terminal-and-shell', topic='terminal-and-shell',
    step=(1, 'Meet Unix and Linux', 'lx-basics-1', 'What an operating system is, where Unix and Linux came from, the terminal and the shell, and how to ask the system for help.', 'Beginner'),
    title='The terminal and the shell', short='Terminal and shell', badge='1.2', minutes=35, added='2026-11-23',
    lead='Tell the terminal, the shell and the console apart, read the prompt, learn the shape of every command, see how the shell finds programs, and use history, Tab and shortcuts like a professional.',
    desc='Terminal emulators, consoles and tty, bash and zsh, the prompt and PS1, root and the # prompt, command syntax with short and long options, quoting names with spaces, builtins, PATH, type and which, history, Tab completion and Readline shortcuts.',
    summary='Terminal versus shell, the prompt, command syntax, options and arguments, builtins and PATH, history and keyboard shortcuts.',
    keywords=['terminal', 'shell', 'bash', 'zsh', 'prompt', 'PS1', 'options', 'arguments', 'PATH', 'type', 'which', 'history', 'tab completion', 'ctrl r', 'ctrl c'],
    recap='<p>The terminal shows text, the shell runs commands. Every command is command, options, arguments. The shell finds programs in PATH. Tab, history and Ctrl R save typing.</p>')
