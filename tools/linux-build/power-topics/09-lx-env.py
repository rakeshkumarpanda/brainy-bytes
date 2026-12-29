# Power tools 4.2: the shell environment. Shell variables and environment variables, export, env, printenv,
# NAME=value cmd, readonly and declare, common variables, PATH and command lookup (alias, function, builtin, PATH,
# hash), aliases and small functions, startup files (/etc/profile, ~/.profile, ~/.bash_profile, ~/.bashrc,
# login and non-login shells, source), history and its expansions, PS1. Sources: bash(1) sections PARAMETERS,
# Shell Variables, COMMAND EXECUTION, INVOCATION, HISTORY, HISTORY EXPANSION, PROMPTING and ALIASES, the GNU Bash
# Reference Manual, environ(7), env(1) and printenv(1) from GNU coreutils, Ubuntu /etc/skel/.profile and .bashrc.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('vars', 'Shell variables and environment variables', f'''
<h3>The note in your pocket and the notice in the hall</h3>
<p>There are two ways in which you can remember something in the morning. You can write a note and put it in your trouser pocket: &ldquo;buy milk&rdquo;. Only you know about it. Or you pin a notice on the board in the hall: &ldquo;The dentist is coming at 3 pm&rdquo;. Everybody who lives in the house can read it.</p>
<p>The shell knows both. A simple shell variable is the note in the pocket. An environment variable is the notice in the hall. The first is known only to the shell in which you are sitting. The second is given along to every program that is started from there.</p>
{cmdtable([
    ('NAME=value', 'Set a shell variable (no spaces around =)', 'city=Pune'),
    ('echo "$NAME"', 'Read it (quote it to keep spaces)', 'echo "I live in $city"'),
    ('export NAME', 'Make it an environment variable', 'export city'),
    ('export NAME=value', 'Set and export in one step', 'export EDITOR=vim'),
    ('NAME=value CMD', 'Set a variable only for one command', 'LANG=C sort names.txt'),
    ('unset NAME', 'Remove a variable', 'unset city'),
    ('env, printenv NAME', 'Show the environment, or one variable', 'printenv HOME'),
    ('declare -p NAME', 'Show how a variable is defined (-x exported, -r read only)', 'declare -p PATH'),
    ('readonly NAME=value', 'A variable that cannot be changed', 'readonly MAX=10')])}
<p>A variable is nothing but a name for a text. <code>city=Pune</code> gives the text Pune the name city. With <code>$city</code> you fetch it out again. There must be no spaces around the equals sign, and that is where nearly everybody stumbles in the first week.</p>
{note('city = Pune with spaces is not an assignment. bash runs a command called city with the arguments = and Pune, and prints city: command not found.', 'warn')}
<p>It helps to understand why the shell is so stubborn here. It reads every line according to the same scheme: the first word is the command, the rest are its arguments. In <code>city = Pune</code> the first word is city. So it looks for a program with this name. It does not know that you meant something else. If there is no gap in it, the whole thing is one word, and only then does it recognise the assignment.</p>
{run('Who can see a variable', """city=Pune
echo "parent: $city"
bash -c 'echo "child before export: [$city]"'
export city
bash -c 'echo "child after export: [$city]"'
bash -c 'city=Delhi'; echo "parent still: $city"
GREETING=hello bash -c 'echo "one command sees: $GREETING"'
echo "afterwards: [$GREETING]"
env | sort""", note='bash -c starts a child shell. It sees city only after export, and its own change to city is lost when it exits. The last command lists the whole environment this page was built with, which was kept small on purpose.')}
<p>With <code>bash -c</code> a second shell is started, a child. The first time it sees nothing between the square brackets. The note was in the pocket of the mother. After <code>export</code> it sees Pune. The note is now hanging in the hall.</p>
<p>Now the next command, and it is the most important in the box. The child sets city to Delhi. Then it ends. The mother still says Pune. The child received a copy of the notice. What it writes on it nobody else sees. In this direction there is no way back. From this follows a rule that explains a good many mysteries: a program can never change the variables of the shell that started it. If you write a script that sets a variable and then run it, there is nothing of it to be seen afterwards. The script was a child. It took its notes with it when it left.</p>
<p><code>GREETING=hello bash -c ...</code> puts the notice up for a single command only. Afterwards the hall is empty again. This is handy if you want to try something once in a different way without leaving anything behind.</p>
{table(['Variable', 'Holds'], [
    ['<code>HOME</code>', 'your home folder, where cd alone takes you'],
    ['<code>USER</code>, <code>LOGNAME</code>', 'your user name'],
    ['<code>PATH</code>', 'folders searched for commands, separated by colons'],
    ['<code>PWD</code>, <code>OLDPWD</code>', 'the current folder and the previous one (cd - uses it)'],
    ['<code>SHELL</code>', 'your login shell'],
    ['<code>LANG</code>', 'language and character set, for example en_IN.UTF-8'],
    ['<code>EDITOR</code>', 'the editor programs such as git and crontab open'],
    ['<code>PS1</code>', 'the look of the prompt'],
    ['<code>HISTSIZE</code>', 'how many commands history keeps in memory']])}
<p>A word about secrets. People like to put passwords and keys into environment variables, because it is better than having them in the code. This is right. But keep in mind that every child gets the notice, including the one that writes an error report and puts the whole environment in it so that somebody can look for the fault. So give a secret only to the program that needs it, and not to the whole house.</p>
''', kw=['variable', 'shell variable', 'environment variable', 'export', 'env', 'printenv', 'unset', 'declare', 'readonly', 'HOME', 'USER', 'LANG', 'EDITOR', 'environ'])

K.lesson('path', 'PATH: how bash finds commands', f'''
<h3>In which drawers is the search made</h3>
<p>You say to a friend in your kitchen: &ldquo;Fetch me the scissors, please.&rdquo; You do not say where they are. The friend looks in the top drawer, then in the second, then in the third. As soon as there are scissors in one, he takes them and stops looking. If there is a better pair in the fourth drawer, he never finds out.</p>
<p>If you type <code>ls</code>, it is the same. ls is a file somewhere on the disk. Where, you have not said. The shell has a list of folders which it goes through from left to right, and it takes the first match. This list is in the variable <code>PATH</code>, and the folders are separated by colons.</p>
{play('lx-cmdpath')}
<p>In the animation you can change both, the command and the list. First type <code>tool</code>, which is in the folder of your own. Then take this folder out of the list. &ldquo;Command not found&rdquo;. The file is still there. It is only that nobody is looking there any more. Then put the folder at the front and at the back, and see when that makes a difference: only when there is something with the same name in two folders.</p>
{run('Adding your own folder of tools', """echo "$PATH"
mkdir -p ~/bin
printf '#!/bin/bash\\necho "hello from my tool"\\n' > ~/bin/tool
chmod +x ~/bin/tool
tool
PATH="$HOME/bin:$PATH"
tool
type tool cd ls
command -v tool""", note='The first tool fails with status 127 because ~/bin is not in PATH yet. Putting the new folder first means your tools win over system ones with the same name. Write PATH="$PATH:$HOME/bin" to put it last instead.')}
<p>The first time <code>tool</code> fails. Then the folder is put at the front, and it works. Read this line closely: <code>PATH="$HOME/bin:$PATH"</code>. On the right stands your new folder, a colon, and then <code>$PATH</code>, that is, everything that was in it up to now. If you forget this second part, the list consists of only one folder, and suddenly there is no ls, no cat and no nano any more. If this happens to you, do not panic. You have only confused this one shell. Open a new window and everything is fine again.</p>
{steps('Make a PATH change permanent', [
    'Open ~/.bashrc in an editor (or ~/.profile for every login).',
    'Add the line export PATH="$HOME/bin:$PATH" at the end.',
    'Run source ~/.bashrc, or open a new terminal, to load it.',
    'Check with echo "$PATH" and type yourcommand.'])}
{note('Never put . (the current folder) in PATH, and never write PATH=~/bin without $PATH. The first lets a file called ls in a shared folder run instead of the real ls. The second leaves you with no commands at all until you open a new terminal.', 'warn')}
<p>The warning about the dot has a practical background. Suppose the current folder were in the list, right at the front. You go into a folder that belongs to somebody else, or that you have just unpacked from an archive, and type <code>ls</code>. If a file with the name ls is lying there, that is what runs, with your rights. This is why under Linux you always have to write <code>./</code> in front of your own programs. It is not a nuisance that somebody forgot to remove. It is a sentence: &ldquo;Yes, I really do mean the one that is lying here.&rdquo;</p>
<h3>Why the old version starts</h3>
<p>You have installed a new version of a program and <code>tool --version</code> still shows the old one. Now you know what to do. <code>type -a tool</code> shows all the places at which there is something with this name, in the order in which the search is made. The first one wins. Usually the old one is in <code>/usr/bin</code> and the new one in <code>/usr/local/bin</code> or in your home folder, and the order in the list is not what you thought.</p>
<p>There is one more special feature. The shell remembers where it last found a command, so as not to have to search every time. In the box you see this as &ldquo;is hashed&rdquo;. If you move a program, it may happen that it goes on looking in the old place and complains. <code>hash -r</code> makes it forget everything. This takes a second and saves you a restart.</p>
''', kw=['PATH', 'command lookup', 'command not found', 'exit 127', '~/bin', 'which', 'type', 'command -v', 'hash', 'builtin', 'precedence'])

K.lesson('startup', 'Startup files, aliases and functions', f'''
<h3>The hotel room and the home</h3>
<p>If you turn a chair round in a hotel room, it is back in its place the next day. What you change at home stays. A terminal window is a hotel room. Everything that you set in it is gone when you close it. If you want something to stay, you have to write it down in a file that the shell reads at every start.</p>
<p>Unfortunately there are several of these files, and which of them is read depends on how you came in.</p>
{table(['File', 'Read by', 'Put here'], [
    ['<code>/etc/profile</code>', 'login shells, for every user', 'system wide settings (the administrator edits it)'],
    ['<code>~/.bash_profile</code>, <code>~/.bash_login</code>, <code>~/.profile</code>', 'login shells, only the first of them that exists', 'environment variables such as PATH and EDITOR'],
    ['<code>~/.bashrc</code>', 'interactive non-login shells', 'aliases, functions, prompt, history settings'],
    ['<code>~/.bash_logout</code>', 'login shells when they exit', 'cleanup']])}
<p>The distinction is not beautiful, and it is history. In former times you signed in once in the morning. This was the login shell, and it set everything up. After that you opened more shells, and they took over the settings. Today you sit at a desktop, open one window after another, and none of them is a login shell. If you come in over ssh, it is one. Hence the well known phenomenon: &ldquo;On my computer it works, but over ssh it does not.&rdquo;</p>
{note('On Ubuntu and Debian, ~/.profile itself runs ~/.bashrc, so putting your settings in ~/.bashrc covers both kinds of shell. Scripts run non-interactively and read none of these files.', 'tip')}
<p>So for you a simple rule is enough: write your things in <code>~/.bashrc</code>. After changing it, type <code>source ~/.bashrc</code>. The word <code>source</code> means: read this file as if I were typing the lines myself, here, in this shell. If you simply ran the file, a child would do it, and you know what a child takes with it when it goes.</p>
{cmdtable([
    ('alias NAME=\'TEXT\'', 'A short name for a longer command', "alias ll='ls -alF'"),
    ('alias', 'List all aliases', 'alias'),
    ('unalias NAME', 'Remove one', 'unalias ll'),
    ('\\ls or command ls', 'Run the real command, skipping an alias', 'command ls'),
    ('NAME() { ... }', 'A function: like an alias but takes arguments', 'mkcd() { mkdir -p "$1" && cd "$1"; }'),
    ('source FILE', 'Run a file in the current shell (same as . FILE)', 'source ~/.bashrc')])}
<h3>Short names for long things</h3>
<p>An alias is a nickname. You say ll and mean <code>ls -alF</code>. A function is a small recipe to which you can give ingredients.</p>
{run('Aliases and functions', """shopt -s expand_aliases
alias ll='ls -alF'
alias gs='git status'
alias
type ll
mkcd() { mkdir -p "$1" && cd "$1"; }
mkcd projects/demo
pwd
type mkcd | head -1""", note='Scripts do not expand aliases unless they run shopt -s expand_aliases, interactive shells have it on already. A function runs inside the current shell, so its cd changes this shell\u2019s folder. A script could not do that, because it runs as a child.')}
<p>The function <code>mkcd</code> in this box is a good example, because it solves a small everyday annoyance. You create a folder, and then you want to go into it. That is always two commands. Now it is one. The <code>$1</code> is what you write after it.</p>
<p>And notice why it has to be a function and not a script. A script would be a child. It would create the folder, go into it itself, and end. You would still be standing where you were before. A function runs in your shell, and so it is you who goes.</p>
<p>An alias cannot do this either, because it only replaces a word and cannot put anything in the middle. As a rule of thumb: if it is only a shorter word, take an alias. As soon as you need something in the middle, take a function.</p>
<p>One piece of advice from experience. Do not give an alias the name of an existing command if it makes the behaviour gentler. Many people write <code>alias rm='rm -i'</code>, so that rm asks first. After half a year you rely on being asked. Then you sit at somebody else&rsquo;s computer, and there nobody asks.</p>
<h3>A second example: the first hour of every new colleague</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small company in Viana do Castelo five people work on the same project. Every new person spends the first morning setting up: which variables, which folder on the search path, which short commands. It is written in a document that has not been right for a year. Duarte has to answer the same questions each time.</p>
<p>He makes a file in the project, <code>setup.sh</code>, with eleven lines. In it is the address of the test database, the folder with the shared tools at the front of the PATH, and three functions that everybody uses. Above each stands a sentence saying what it is for. In the document there is now only one line: write <code>source ~/project/setup.sh</code> at the end of your <code>.bashrc</code>.</p>
<p>The passwords are not in it. For those he writes <code>source ~/.secrets</code> if this file exists, and it belongs to each person alone, with permissions that let nobody else read it.</p>
<p>When Lídia starts in spring, it takes her ten minutes. A week later she adds a twelfth line herself, since she had noticed something that was missing. That is the real gain. As long as it was a document, nobody corrected it. Now it is a file that everybody uses daily, and what is used daily is kept in order.</p>
''', kw=['.bashrc', '.profile', '.bash_profile', '/etc/profile', 'login shell', 'non-login shell', 'source', 'alias', 'unalias', 'function', 'startup files'])

K.lesson('history', 'History and the prompt', f'''
<h3>The memory of the shell</h3>
<p>The shell remembers what you typed. It is one of the greatest conveniences of the command line, and many people use only the arrow up from it, forty times in a row.</p>
{cmdtable([
    ('history', 'List past commands with numbers', 'history | tail -20'),
    ('!!', 'Run the last command again', 'sudo !!'),
    ('!N', 'Run command number N', '!42'),
    ('!string', 'Run the last command that started with string', '!ssh'),
    ('!$', 'The last word of the previous command', 'mkdir reports && cd !$'),
    ('Ctrl+R', 'Search history as you type, press again for older matches', 'Ctrl+R then type ssh'),
    ('history -c', 'Clear the list in memory', 'history -c')])}
<p>Learn one single key combination: Ctrl+R. Press it and type a piece of the command that you remember, &ldquo;backup&rdquo; for instance. The shell shows you the last one in which it occurs. Press Ctrl+R again, and it goes further back. Enter runs it, the arrow to the right lets you change it first. A long command from three weeks ago is back in two seconds. People who have got used to this cannot imagine any more how they worked before.</p>
<p><code>!!</code> is the whole last command. Most people know it only from one situation, and in that it is unbeatable: you have typed something long, and it says &ldquo;Permission denied&rdquo;. <code>sudo !!</code> says: the same again, but with power.</p>
{table(['PS1 code', 'Shows'], [
    ['<code>\\u</code>', 'user name'], ['<code>\\h</code>', 'host name up to the first dot'],
    ['<code>\\w</code>', 'current folder, with ~ for home'], ['<code>\\W</code>', 'only the last part of the folder'],
    ['<code>\\$</code>', '# for root, $ for everyone else'], ['<code>\\t</code>', 'time as HH:MM:SS'],
    ['<code>\\n</code>', 'a new line']])}
{sample('Reusing history', """history | tail -3
!!
sudo !!
PS1='[\\t] \\u:\\W\\$ '""", ['  501  cd /var/log\n  502  ls -l syslog\n  503  tail -n 2 syslog', 'tail -n 2 syslog\ntail: cannot open \'syslog\' for reading: Permission denied', 'sudo tail -n 2 syslog\nNov 23 09:00:00 brainy systemd[1]: Started Daily apt download activities.\nNov 23 09:00:02 brainy CRON[812]: (root) CMD (run-parts /etc/cron.hourly)', '[09:45:12] learner:log$'], note='bash prints the expanded command before running it, so you always see what !! turned into. The new prompt shows the time, the user and the last part of the folder.')}
<p>In the example you see exactly this. The shell first shows what <code>!!</code> has turned into, and then runs it. So you can always check it.</p>
<p>A small thing about secrets, once again. What you type is in the file <code>~/.bash_history</code>, in plain text. If you type a password into a command, it is written there, and it will still be there in a year. On Ubuntu there is a simple way out: put a space in front of the command, and it will not be recorded. Better still is not to write passwords into commands at all but to let yourself be asked for them.</p>
<h3>The prompt tells you where you are</h3>
<p>The text in front of the cursor comes from the variable <code>PS1</code>. You can design it as you like. That looks like a game, and it has a serious side. Whoever works on three computers at the same time has three windows that look the same. Sooner or later a command ends up in the wrong one. If the name of the real server stands in the prompt in red, this happens much less often. It is the same reason why the lid of the bottle with cleaning fluid has a different colour from that of the lemonade.</p>
{lab('Shape your shell', [
    ('Create a shell variable <code>city</code> with the value <code>Pune</code>.', 'city=Pune', [{'env': ['city', 'Pune']}]),
    ('Export <code>city</code> so child programs can see it.', 'export city', [{'exported': 'city'}]),
    ('Prove it: start a child shell that prints <code>$city</code>.', "bash -c 'echo $city'", [{'cmd': r'bash\s+-c'}, {'out': '^Pune$'}]),
    ('Make a folder <code>~/bin</code> and add it to the front of PATH.', 'mkdir -p ~/bin && export PATH="$HOME/bin:$PATH"', [{'exists': 'bin', 'type': 'd'}, {'envre': ['PATH', '^/home/learner/bin:']}]),
    ('Create the alias <code>ll</code> for <code>ls -alF</code>.', "alias ll='ls -alF'", [{'alias': ['ll', 'ls -alF']}]),
    ('Ask bash what <code>cd</code> is.', 'type cd', [{'cmd': r'^type\s+cd'}, {'out': 'builtin'}]),
    ('Show your last three commands from history.', 'history | tail -n 3', [{'cmd': r'history'}, {'out': 'type cd'}])])}
''', kw=['history', '!!', '!$', '!N', 'Ctrl+R', 'reverse search', '.bash_history', 'HISTSIZE', 'PS1', 'prompt', 'sudo !!'])

K.lesson('levels', 'The environment from school to research', f'''
<h3>What a program inherits</h3>
<p>If you now put together the last two chapters, a complete picture emerges. When a program starts, it gets a small rucksack from its parent. In it are the three channels, 0, 1 and 2. The folder in which it stands. The user as whom it is running. And a copy of all the environment variables. That is all. It knows nothing else about the world.</p>
<p>This explains one of the most frequent questions of all: &ldquo;In the terminal it runs, but at night by cron it does not.&rdquo; At night another parent starts it. cron has a very small rucksack: hardly any variables, a short PATH, another folder. Your <code>.bashrc</code> is not read. The program is the same. The rucksack is different. In the chapter on scheduling you will see how one deals with it.</p>
{ladder(
    '<p>Variables store values by name. export passes them to programs you start. PATH lists the folders where commands live, and ~/.bashrc keeps your settings for every new terminal.</p>',
    '<p>The environment is an array of NAME=value strings handed to a program by execve() and read with getenv(). Child processes get a copy, which is why scripts cannot change the caller and why source exists. Command lookup order is alias, function, builtin, then PATH, and the result is cached in a hash table that hash -r clears.</p>',
    '<p>Environment variables are a security boundary: sudo resets most of them (env_reset in sudoers) and setuid programs ignore LD_PRELOAD and LD_LIBRARY_PATH, which would otherwise let a user inject code. Services under systemd do not read shell startup files at all and get their environment from Environment= lines. The twelve factor app method stores configuration in environment variables so the same container image runs in testing and production.</p>',
    '<p>Shells keep evolving: zsh and fish add richer completion and history search, and tools such as direnv load project specific variables when you enter a folder. Shellshock (CVE-2014-6271) showed the danger of parsing environment values: bash ran code hidden after function definitions in variables, which web servers passed in from HTTP headers. Research on secret management (Vault, SOPS) moves passwords out of plain environment variables, which leak through /proc/PID/environ, crash reports and child processes.</p>')}
{scene('the missing tool after reboot', '<p>A developer installs a tool into ~/.local/bin and it works, but after logging in again the shell says command not found. <code>echo "$PATH"</code> shows the folder is missing. The developer had typed <code>export PATH=...</code> only in the terminal. Adding the same line to ~/.bashrc and running <code>source ~/.bashrc</code> makes it permanent, and <code>type tool</code> now prints the full path.</p>')}
<p>On a server the same idea appears in a larger form. Programs there often get their settings only through environment variables: the address of the database, the mode, the port. So the same program can run on the test computer and on the real one, without a line in it having to be changed. Only the notice in the hall is a different one.</p>
<h3>A wrong belief: if I set it in the terminal, it is set</h3>
<p>It is set, in this window, until you close it. The window beside it knows nothing about it. The program that has already been running for an hour knows nothing about it either, because it received its rucksack when it started, and nobody puts anything into it afterwards. If you have changed a variable and a service does not react, then restart the service. This single sentence answers perhaps a third of all the questions on this subject.</p>
<h3>What you should take with you</h3>
<ul><li><code>name=value</code> without spaces, <code>$name</code> to read. Without <code>export</code> only your own shell knows it.</li><li>Children get a copy. They can never change anything in the parent.</li><li><code>PATH</code> is the list of drawers, searched from left to right. The first match wins. <code>type -a</code> shows all.</li><li>What is to stay belongs in <code>~/.bashrc</code>. Load it afterwards with <code>source</code>.</li><li>Ctrl+R searches your memory, <code>sudo !!</code> repeats with power.</li><li>What starts elsewhere has a different environment.</li></ul>
<p>Something for today: write a function called <code>today</code> into your <code>.bashrc</code> that prints the date and underneath it lists all files in your home folder that were changed today. You have all the parts: <code>date</code>, and <code>find</code> with <code>-mtime -1</code>. Open a new window and try it out. It is the first command that you have built for yourself, and it will be there again tomorrow.</p>
''', kw=['execve', 'getenv', 'environ', 'hash -r', 'LD_PRELOAD', 'env_reset', 'sudo environment', 'systemd Environment', 'twelve factor', 'Shellshock', 'CVE-2014-6271', 'direnv', 'secrets'])

K.quiz('e', 'Which line correctly sets a variable?', ['city = Pune', 'city=Pune', '$city=Pune', 'set city Pune'], 1, 'No spaces.', 'Spaces would make bash run a command called city.')
K.quiz('e', 'What does export do to a variable?', ['Deletes it', 'Copies it into the environment of programs started later', 'Saves it to disk', 'Makes it read only'], 1, 'Children see it.', 'Exported variables are passed to child processes.')
K.quiz('e', 'Which variable lists the folders searched for commands?', ['HOME', 'PATH', 'SHELL', 'PWD'], 1, 'Search path.', 'PATH holds colon separated folders.')
K.quiz('e', 'Which key combination searches your command history as you type?', ['Ctrl+H', 'Ctrl+R', 'Ctrl+S', 'Ctrl+F'], 1, 'R for reverse.', 'Ctrl+R starts reverse incremental search.')
K.quiz('m', 'A script runs cd /tmp. Why is your terminal still in the old folder afterwards?', ['cd is broken in scripts', 'The script ran in a child process with its own current folder', 'Scripts cannot use cd', '/tmp is read only'], 1, 'Child copy.', 'Use source script.sh to run it in the current shell.')
K.quiz('m', 'After PATH=~/bin (without $PATH) ls fails. Why?', ['ls was deleted', 'PATH now holds only ~/bin, so /usr/bin is not searched', 'ls needs sudo', 'The alias is wrong'], 1, 'Replaced, not added.', 'Always keep the old value: PATH="$HOME/bin:$PATH".')
K.quiz('m', 'You edited ~/.bashrc. How do you load the change into the current shell?', ['restart the computer', 'source ~/.bashrc', 'bash ~/.bashrc', 'export ~/.bashrc'], 1, 'Run it here.', 'source reads the file in the current shell.')
K.quiz('m', 'What does sudo !! do?', ['Deletes history', 'Runs the previous command again with sudo', 'Runs sudo twice', 'Shows sudo help'], 1, 'Bang bang.', '!! expands to the last command.')
K.quiz('m', 'What does LANG=C sort names.txt do?', ['Sets LANG for the rest of the session', 'Runs sort with LANG=C for this one command only', 'Fails', 'Sorts in reverse'], 1, 'Prefix assignment.', 'A NAME=value before a command applies only to it.')
K.quiz('h', 'Which file does an interactive non-login bash read?', ['~/.profile', '~/.bashrc', '/etc/profile', '~/.bash_logout'], 1, 'New terminal window.', 'bash(1) INVOCATION: interactive non-login shells read ~/.bashrc.')
K.quiz('h', 'In what order does bash look for a command name?', ['PATH, builtin, alias', 'alias, function, builtin, PATH', 'function, PATH, alias', 'builtin, PATH, function'], 1, 'Aliases expand first.', 'Aliases, then functions, builtins, then PATH.')
K.quiz('h', 'Why must cd be a builtin command?', ['It is faster', 'A separate program could only change its own folder, not the shell’s', 'For security', 'Because it has no options'], 1, 'Process boundaries.', 'Each process has its own current folder.')
K.quiz('x', 'Why does sudo reset most environment variables by default?', ['To save memory', 'So a user cannot change how root programs behave, for example with LD_PRELOAD', 'Because root has no environment', 'To speed up logins'], 1, 'Privilege boundary.', 'env_reset in sudoers removes variables that could inject code.')

K.calc('e', 'PATH=/home/learner/bin:/usr/local/bin:/usr/bin:/bin. How many folders are searched for a missing command?', '4', 'Count the parts between colons.', ['Split at each colon.', 'Four folder names.', eq('4')], check=4)
K.calc('e', 'tool exists in /usr/bin and in /home/learner/bin. With the PATH above, which position (1 to 4) wins?', '1', 'Left to right.', ['bash stops at the first match.', '/home/learner/bin is position 1.', eq('1')], check=1)
K.calc('m', 'HISTSIZE=1000 and you have typed 1250 commands in this shell. How many are listed by history?', '1000', 'Keeps the newest.', ['Only HISTSIZE lines stay in memory.', 'The oldest 250 are dropped.', eq('1000')], check=1000)
K.calc('m', 'A parent exports 3 variables and keeps 5 unexported. How many of those 8 does a child shell see?', '3', 'Only exported.', ['Exported: 3.', 'Unexported stay in the parent.', eq('3')], check=3)
K.calc('m', 'history shows command 40 to 49. You run !45 then history again. What number does the new entry get?', '50', 'Next number.', ['The last entry was 49.', 'The expanded !45 is saved as a new line.', eq('50')], check=50)
K.calc('h', 'A command is not found and PATH has 6 folders, each check taking 0.2 ms. How many ms does bash spend searching?', '1.2', 'Every folder is tried.', ['A miss checks all 6 folders.', '6 × 0.2 ms.', eq('1.2 ms')], check=1.2)

K.must('Variables', 'NAME=value with no spaces, read with "$NAME". export passes it to children, as a copy. NAME=value CMD sets it for one command.')
K.must('PATH', 'Colon separated folders, searched left to right after aliases, functions and builtins. Add with PATH="$HOME/bin:$PATH", never without $PATH.')
K.must('Startup', '~/.bashrc for aliases, functions and prompt. Login shells read ~/.profile. source ~/.bashrc applies edits now.')
K.must('Alias and function', "alias ll='ls -alF' for short names. A function takes arguments and runs in the current shell.")
K.must('History', 'history, !! and sudo !!, !N, !$, Ctrl+R to search. PS1 sets the prompt with codes for user, host, folder and time.')

T = K.topic(
    slug='environment', topic='environment',
    step=(4, 'Processes and the shell environment', 'lx-power-4', 'See and control running programs with ps, top, signals and job control, then shape your shell with variables, PATH, aliases and startup files.', 'Intermediate'),
    title='The shell environment: variables, PATH and startup files', short='Variables and PATH', badge='4.2', minutes=45, added='2026-11-23',
    lead='Set and export variables, understand what child processes can see, control where commands come from with PATH, keep your aliases and functions in ~/.bashrc, and reuse history like a professional.',
    desc='Shell variables and environment variables, export, env, printenv, NAME=value before a command, declare and readonly, common variables, PATH and the lookup order of alias, function, builtin and PATH, hash, aliases and functions, login and non-login startup files, source, history expansion with !! !N !$ and Ctrl+R, PS1, and how the environment works inside and why it matters for security.',
    summary='Variables and export, PATH lookup, .bashrc and .profile, aliases, functions, history and the prompt.',
    keywords=['environment variable', 'export', 'PATH', '.bashrc', '.profile', 'alias', 'source', 'history', 'PS1', 'env', 'printenv', 'login shell', 'Ctrl+R'],
    recap='<p>Variables live in one shell until exported, and children only ever get copies. PATH decides which program a name runs. ~/.bashrc brings your aliases, functions and prompt back in every terminal.</p>')
