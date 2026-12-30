# Foundations 1.3: getting help. Sources: man(1) and man-pages(7) (section numbers and page layout), the bash help
# builtin, GNU coding standards (--help and --version), info(1), whatis(1) and apropos(1) from man-db, the tldr-pages
# project. The build container is a minimal image without manual pages, so man output is shown as a typical example.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('man', 'The manual: man pages', f'''
<h3>The booklet in the glove compartment</h3>
<p>In almost every car there is a booklet in the glove compartment, and almost nobody has read it. Then on a rainy evening in November an orange lamp lights up that you have never seen before. You ask your brother in law on the telephone. He says it is surely the brakes. You search on the internet and find a page for a different year of manufacture, where the lamp means something else. After half an hour you open the glove compartment. Page 74, a drawing of the lamp, one sentence: tyre pressure too low.</p>
<p>Linux has such a booklet, and it is always there. It works without internet, and it describes exactly the version that is installed on this computer. It opens when you type <code>man</code> and the name of a command. <code>man</code> stands for manual.</p>
{sample('Open the manual page of ls', 'man ls', """LS(1)                         User Commands                         LS(1)

NAME
       ls - list directory contents

SYNOPSIS
       ls [OPTION]... [FILE]...

DESCRIPTION
       List  information  about  the FILEs (the current directory by default).
       Sort entries alphabetically if none of -cftuvSUX nor --sort is specified.

       -a, --all
              do not ignore entries starting with .""", note='This build machine has no manual pages installed, so this is how the top of the page looks on Ubuntu 24.04. The (1) means section 1, user commands.')}
<p>The pages look dry, and there is a reason for this. In November 1971 Ken Thompson and Dennis Ritchie wrote the first manual for Unix, on paper. Each command got a page, with the name, the way it is called, and a description. This order has been kept for more than fifty years. Whoever has understood one page can read all the others, since the same thing is always in the same place.</p>
{table(['Heading', 'What you find there'], [
    ['NAME', 'The command and a one line description'],
    ['SYNOPSIS', 'How to call it. [ ] means optional, ... means can repeat, so ls [OPTION]... [FILE]... means zero or more options then zero or more files'],
    ['DESCRIPTION', 'What it does and every option'],
    ['EXIT STATUS', 'The numbers it returns, 0 for success'],
    ['EXAMPLES', 'Ready to copy uses (not every page has them)'],
    ['SEE ALSO', 'Related pages, for example cp(1) and dir_colors(5)']])}
<p>Compare this with the line for copying, which reads <code>cp [OPTION]... SOURCE... DIRECTORY</code>. Here SOURCE and DIRECTORY stand without brackets, so both have to be there. SOURCE has dots behind it, so there may be several. DIRECTORY has none, so there is exactly one, and it stands at the end. From one line you have learned that you can copy ten files at once into a folder, and in which order you have to write them. Nobody had to show you an example.</p>
<p>The most difficult line is the one under SYNOPSIS. It is written in a small secret language, and you need only three signs. Square brackets mean &ldquo;may be left out&rdquo;. Three dots mean &ldquo;as many of these as you like&rdquo;. Words in capital letters are placeholders, for which you put in something of your own. So <code>ls [OPTION]... [FILE]...</code> says: the word ls, then perhaps options, as many as you like, and then perhaps files, as many as you like. Now you also know why <code>ls</code> works quite by itself.</p>
{table(['Key inside man', 'What it does'], [
    ['Space or Page Down', 'Next screen'], ['b or Page Up', 'Previous screen'], ['/word then Enter', 'Search forward for word'],
    ['n and N', 'Next and previous match'], ['g and G', 'Top and bottom of the page'], ['h', 'Help on all keys'], ['q', 'Quit, back to the prompt']])}
<p>There is one more part of the page that is worth a look, the one right at the bottom with the title SEE ALSO. There stand the relatives of the command. In the page of <code>ls</code> you will find the one that explains the colours. In the page of <code>cp</code> you will find the one for installing files. It is like the shelf in the library on which the book you were looking for stands. The neighbours to the left and right are often just as interesting.</p>
<p>Do not read a manual page from top to bottom. Nobody does that. You open it, press <code>/</code>, type a word such as <code>size</code>, press Enter, and with <code>n</code> you jump from one place to the next until the right one comes. Then <code>q</code>, and you are back. If you remember only these three keys, that is enough for years. The last one is the most important of all, because every beginner has once been trapped in a manual page and did not know how to get out.</p>
''', kw=['man', 'manual page', 'man pages', 'SYNOPSIS', 'less', 'pager', 'q to quit'])

K.lesson('sections', 'Manual sections and searching the manual', f'''
<h3>A library with eight rooms</h3>
<p>In a town library there are eight rooms. In room one there are cookery books, in room five the forms, in room eight the books for the staff. If you ask at the desk for &ldquo;bread&rdquo;, the woman says: &ldquo;Which room? In room one there is a recipe, in room five the rules on what may be written on the label.&rdquo;</p>
<p>The manual of Linux is divided up like this. The rooms are called sections, and they come from the time when the manual really was a book with chapters.</p>
{table(['Section', 'Contains', 'Example'], [
    ['1', 'User commands', 'ls(1), passwd(1)'], ['2', 'System calls, the kernel’s services', 'open(2), fork(2)'],
    ['3', 'Library functions, mostly C', 'printf(3)'], ['4', 'Special files, usually in /dev', 'null(4)'],
    ['5', 'File formats and configuration files', 'passwd(5), crontab(5)'], ['6', 'Games', 'fortune(6)'],
    ['7', 'Overviews and conventions', 'man-pages(7), signal(7), regex(7)'], ['8', 'System administration commands, usually for root', 'mount(8), useradd(8)']])}
<p>For daily work you need three of them. Section 1 describes commands that everybody uses. Section 5 describes files, that is, how the lines in a settings file have to look. Section 8 contains commands for the administration.</p>
<p>There are names that occur in two rooms. <code>passwd</code> is the command with which you change your password. It is also the file in which the users of the computer are listed. If you type <code>man passwd</code>, you get the first. If you want the second, say the room: <code>man 5 passwd</code>.</p>
{fxs(fx('A page from one section', '<code>man 5 passwd</code>', 'Without the number, man shows the first section that has the page, here passwd(1), the command.', key=True),
     fx('Search page descriptions', '<code>man -k word</code> = <code>apropos word</code>', 'Lists every page whose NAME line contains the word, with its section.', key=True),
     fx('One line summary', '<code>whatis ls</code> = <code>man -f ls</code>', 'Prints only the NAME line.'))}
<p>You will often see a number in brackets behind a command, in books, in forums, and also in this course: <code>ls(1)</code>, <code>crontab(5)</code>. This is not a mysterious mathematical function. It is only the number of the room.</p>
{note('When people write ls(1) or crontab(5) in a book or chat, the number is the manual section. Read crontab(5) as: run man 5 crontab.', 'exam')}
<p>Do not be surprised that there are a section 2 and a section 3. They are for people who write programs in C. Section 2 describes the orders that the kernel accepts, section 3 describes ready made functions. If you type <code>man printf</code> one day, you will get the command from section 1. A programmer who wants the function types <code>man 3 printf</code>. You will meet section 2 again in the last part of this course, when you look over the kernel&rsquo;s shoulder.</p>
<h3>When you do not know the name</h3>
<p>A booklet that is sorted by names has a weakness. It helps you only if you already know the name. But often you know only what you want: copy files, show the memory, change the time zone.</p>
<p>For this there is <code>apropos</code>. It goes through the one line descriptions of all the pages and shows those in which your word appears.</p>
{sample('Find commands when you do not know their name', 'apropos "copy files"', """cp (1)               - copy files and directories
cpio (1)             - copy files to and from archives
install (1)          - copy files and set attributes
rsync (1)            - a fast, versatile, remote (and local) file-copying tool""", note='apropos searches a small database that is rebuilt by mandb, usually every day. On a fresh system run sudo mandb once if apropos finds nothing.')}
<p>You wanted to copy files, and you received four suggestions. The first is the everyday one. The last one can even do it from one computer to another. You would not have looked for it, because you did not know that it exists. That is the nicest thing about searching in a manual: you find things that you were not looking for.</p>
''', kw=['man sections', 'man 5', 'apropos', 'man -k', 'whatis', 'mandb', 'section 1', 'section 8'])

K.lesson('quick', 'Quick help: --help, help, info and tldr', f'''
<h3>The short note on the fridge</h3>
<p>Beside the thick instruction manual of the washing machine there is often a note on the door, written by hand: &ldquo;Coloured things 40, button 3, powder on the left&rdquo;. It does not explain anything. It only reminds you.</p>
<p>For most commands there is such a note. You add <code>--help</code> and get a short summary straight into the window.</p>
{cmdtable([
    ('COMMAND --help', 'Prints a short summary of the options straight into the terminal. Almost every GNU program has it.', 'ls --help | head'),
    ('help BUILTIN', 'Help for commands built into bash, which have no man page of their own', 'help cd'),
    ('COMMAND --version', 'Shows which version you have, useful before you read a web page about it', 'ls --version'),
    ('info COMMAND', 'The GNU manual, longer and with chapters and links. Move with Tab and Enter, q quits', 'info coreutils'),
    ('tldr COMMAND', 'Community written short examples (install the tldr client first)', 'tldr tar')])}
{run('Quick help, run for real', '''ls --help | head -n 4
help cd | head -n 3
ls --version | head -n 1''', note='The GNU coding standards ask every GNU program to support --help and --version, which is why they work almost everywhere on Linux.')}
<p>Look at what is after the vertical line. <code>head -n 4</code> lets only the first four lines through. Otherwise the note for <code>ls</code> would be longer than your screen, and what you were looking for would have shot past at the top. You will learn how this works in detail in the part on power tools. For now it is enough to know the trick.</p>
<p>The second command shows an exception. <code>cd</code> is not a program, as you know from the last chapter. The shell can do it from memory. So it has no manual page of its own, and the shell answers with its own command <code>help</code>.</p>
<p>The third shows the version. This seems unimportant until you follow instructions from the internet and an option does not exist. Then this is the first question: is my version older than the instructions?</p>
<p>By the way, that nearly all programs understand <code>--help</code> and <code>--version</code> is not an accident. The GNU project wrote it down as a rule for everything that belongs to it, and the others adopted it.</p>
<p>Since 2013 there has also been tldr, short for &ldquo;too long, didn&rsquo;t read&rdquo;. Volunteers have collected five or six examples for each command, without any theory. For <code>tar</code>, whose options nobody can remember, this is worth its weight in gold. You have to install it first.</p>
{note('help only knows shell builtins (cd, echo, export, type, history). For a builtin, man cd usually opens the long bash manual instead, so try help first.', 'tip')}
{note('Options that work on Linux may not work on macOS, because macOS uses BSD versions of many tools. When an example from the web fails, check --version and the local man page.', 'warn')}
''', kw=['--help', 'help builtin', '--version', 'info', 'tldr', 'GNU coding standards', 'BSD vs GNU'])

K.lesson('practice', 'Getting unstuck, step by step', f'''
<h3>The detective&rsquo;s five questions</h3>
<p>If you watch somebody who is good with Linux, one thing strikes you. They do not know the answer more often than you do. They get stuck just as often. But they have a fixed order in which they proceed, and they do not become nervous.</p>
<p>Notice what comes first in this order and what comes last. First comes what is nearest and costs least: a word, a glance at a short note. Only at the very end comes the search on the internet. Many people do it the other way round and wonder why the answers do not fit. An answer from the internet was written for a different computer, in a different year, for a different person. The note on your own computer was written for you.</p>
{steps('From stuck to solved', [
    'Do you know the command name? If not, run <code>apropos word</code> with a word that describes the job.',
    'Need a reminder of one option? Run <code>COMMAND --help | less</code> or <code>help COMMAND</code> for a builtin.',
    'Need the full story? Run <code>man COMMAND</code>, press / and type the option or word you need.',
    'Got an error message? Read it slowly. Linux errors usually name the file and the reason, for example "No such file or directory" or "Permission denied".',
    'Still stuck? Search the web with the exact error text in quotes and the name of your distribution, and check that the answer matches your version.'])}
<p>The fourth step is the one that most people skip. An error message appears, red or not, in English, and the eye slides over it. &ldquo;It does not work.&rdquo; But the message nearly always says exactly what is wrong. It is as if a doctor asked where it hurts, and you answered: &ldquo;It hurts.&rdquo; The answer to where is already on the screen.</p>
<p>An error message on Linux usually has three parts, separated by colons. First who is speaking, then what it is about, and at the end why. <code>ls: cannot access 'nofolder': No such file or directory</code>. ls is speaking. It is about nofolder. The reason: there is no such thing. Get into the habit of reading from the back. The end is the reason.</p>
{table(['Common error', 'What it means', 'First thing to try'], [
    ['command not found', 'The program is not installed, misspelled, or not in PATH', 'Check spelling, then type, then install the package'],
    ['No such file or directory', 'The path is wrong', 'pwd and ls to see where you are, Tab to complete the name'],
    ['Permission denied', 'You lack the right to read, write or run it', 'ls -l to see the permissions, sudo only if it is a system file you mean to change'],
    ['Is a directory', 'You gave a folder to a command that wants a file', 'Use ls for folders, or the -r option where it exists'],
    ['Usage: ...', 'The options or arguments are wrong', 'Read the usage line, it is a short SYNOPSIS']])}
<p>These five messages make up perhaps nine out of ten of everything you will see in the first year. With the first, look at the spelling. With the second, look at where you are standing. With the third, consider whether you are supposed to be allowed to do it. The last thought is important. Many people type <code>sudo</code> in front of it when they see &ldquo;Permission denied&rdquo;, because it then works. It is as if a door is locked and you kick it in without reading what is written on it.</p>
{lab('Find help without leaving the terminal', [
    ('Read the short manual of <code>ls</code> with man.', 'man ls', [{'cmd': r'^\s*man\s+ls'}]),
    ('Read the manual of <code>man</code> itself to see the section numbers.', 'man man', [{'cmd': r'^\s*man\s+man'}, {'out': 'Sections'}]),
    ('Ask the shell what kind of command <code>history</code> is.', 'type history', [{'cmd': r'type\s+history'}, {'out': 'builtin'}]),
    ('Make an error on purpose: list a folder that does not exist, <code>nofolder</code>.', 'ls nofolder', [{'out': 'No such file or directory'}]),
    ('Run a command that is not installed in the practice shell, <code>banana</code>, and read the error.', 'banana', [{'out': 'command not found'}])])}
<h3>A second example: the message that nobody read</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the town archive of Kamnik Blaž looks after the scanned church registers. One morning a script that has been running for two years no longer works. He asks in a forum: &ldquo;My backup is broken, please help.&rdquo; Three people answer with three different suspicions. He tries all of them. After two hours it is still not working.</p>
<p>Then a fourth person writes: &ldquo;Please copy the exact message here.&rdquo; Blaž scrolls up and copies it: <code>cp: error writing '/backup/1874.tif': No space left on device</code>. While he is still pasting it in, he sees it himself. There is no space left. The disk is full.</p>
<p>He had seen the message in the morning. He had only recognised it as &ldquo;red text&rdquo; and not read it as a sentence. Since then he has had a small rule for himself: before he asks somebody, he reads the message aloud and says in his own words what it means. In more than half of the cases he does not need to ask any more.</p>
<p>And when he does ask, he now writes three things: what he typed, what came back, and what he had expected. With these three things strangers can help.</p>
''', kw=['error messages', 'No such file or directory', 'Permission denied', 'command not found', 'troubleshooting', 'apropos'])

K.lesson('levels', 'Documentation from school to research', f'''
<h3>The map and the memory</h3>
<p>Taxi drivers in some cities used to have to learn the whole street map by heart. Today nobody expects this of anyone. What is still expected is that you can read a map, that you recognise when it is out of date, and that you do not drive into the river because a voice tells you to.</p>
<p>It is similar with Linux. Nobody knows all the options of <code>ls</code>. There are more than fifty. What matters is that you can find them quickly and can judge whether the place where you found them is reliable. The manual on the computer always fits your version. A page from 2012 on the internet may describe something that no longer exists.</p>
{ladder(
    '<p>Linux has a book of instructions built in. Type man and the name of a command, and it tells you how to use it. Press q to close the book.</p>',
    '<p>Manual pages are grouped into sections (1 commands, 2 system calls, 3 library calls, 5 file formats, 8 admin commands). man -k searches descriptions. Builtins are explained by help, GNU programs answer --help and --version, and info holds longer GNU manuals.</p>',
    '<p>Man pages are written in the roff typesetting language with the man or mdoc macros and rendered by groff or mandoc. mandb indexes them for whatis and apropos. The Linux man-pages project documents the kernel and glibc interfaces in sections 2, 3, 4, 5 and 7, and is the reference for system programmers alongside POSIX.</p>',
    '<p>Research on documentation includes studies of how developers search for help, automatic generation of examples from manuals, checking that documentation matches code behaviour, and using language models to explain commands. Projects such as explainshell map each word of a command line to the matching part of its man page.</p>')}
{scene('a job interview', '<p>An interviewer asks how you would find the option that makes cp keep file times. A strong answer is not a guess: "I would run man cp and search for time with /time, which shows --preserve, or check cp --help." Showing how you find answers is valued as much as remembering them.</p>')}
<p>There is also a tool for the opposite case. Somebody gives you a long line full of options, and you want to know what it does before you press Enter. The website explainshell takes such a line apart and shows under every piece the sentence from the manual that belongs to it. If you have no internet at hand, do it yourself: one word after the other, each time <code>man</code>, then <code>/</code> and the option. A line that you do not understand is like a contract in a foreign language. You do not sign it because the person who hands it to you is friendly.</p>
<p>The pages themselves are written in one of the oldest languages that still exists on computers. It is called roff and comes from the early 1970s. The people at Bell Labs received money for a new computer partly because they promised to build a system for typesetting patent applications with it. The manual was then set with the same program. So behind the plain letters in your window there is a piece of history, and it still works.</p>
<h3>A wrong belief: looking things up is for beginners</h3>
<p>It is the other way round. Beginners guess. They try <code>-r</code>, then <code>-R</code>, then <code>--recursive</code>, and with a harmless command that does not matter. People with experience open the manual page, because they once guessed with a command that was not harmless. Looking something up takes twenty seconds. In a job interview, too, &ldquo;I would look it up in man cp, under preserve&rdquo; is a better answer than a guess that happens to be right.</p>
<p>One more word about help from an AI assistant. It explains commands well and finds the name you do not know. But it sometimes invents an option that sounds plausible. So treat it like the brother in law on the telephone. He is quick, and he is often right. Before you type something that changes or deletes, look into the booklet: <code>man</code>, then <code>/</code> and the option. If it is not there, it does not exist.</p>
<h3>What you should take with you</h3>
<ul><li><code>man command</code> is the manual. <code>/</code> searches, <code>n</code> jumps further, <code>q</code> ends it.</li><li>In the synopsis <code>[ ]</code> means optional, and <code>...</code> means as many as you like.</li><li>The number in brackets is the section: 1 for commands, 5 for files, 8 for administration.</li><li><code>apropos word</code> helps when you know the job but not the name.</li><li><code>--help</code> for programs, <code>help</code> for what the shell can do itself.</li><li>Read error messages from the back: the reason is at the end.</li></ul>
<p>Something for today: find out with the manual which option of <code>ls</code> shows the newest file first, and which one turns the order round. Do not use a search engine. Look at how long it took you. Next week do it again with a different command. You will notice that it is the searching that you have learned, and not the option.</p>
''', kw=['roff', 'groff', 'mandoc', 'man-pages project', 'explainshell', 'documentation'])

K.quiz('e', 'Which command shows the manual page of cp?', ['help cp', 'man cp', 'cp man', 'info --cp'], 1, 'Three letters for manual.', 'man cp opens the manual page.')
K.quiz('e', 'Which key leaves a man page?', ['Esc', 'q', 'Ctrl X', 'Enter'], 1, 'Quit.', 'The pager less quits with q.')
K.quiz('e', 'How do you search for the word size inside a man page?', ['Type /size and press Enter', 'Type search size', 'Press F3', 'Type ?size?'], 0, 'Slash searches forward.', 'In less, /word searches forward and n goes to the next match.')
K.quiz('e', 'Which gives help for the bash builtin cd?', ['man cd only', 'help cd', 'cd --manual', 'whatis cd only'], 1, 'Builtins have their own help.', 'help explains shell builtins.')
K.quiz('m', 'Which manual section holds file formats such as /etc/passwd?', ['1', '2', '5', '8'], 2, 'Configuration files.', 'Section 5 is file formats. man 5 passwd explains the file.')
K.quiz('m', 'You forgot the name of a command that compresses files. What do you run?', ['man compress-files', 'apropos compress', 'help compress', 'which compress'], 1, 'Search descriptions.', 'apropos (man -k) searches the NAME lines of all pages.')
K.quiz('m', 'In the synopsis ls [OPTION]... [FILE]..., what do the brackets mean?', ['Required', 'Optional', 'Type the brackets', 'Comments'], 1, 'You can run plain ls.', '[ ] means optional and ... means it can repeat.')
K.quiz('m', 'mount(8) in a document tells you that mount is', ['a library call', 'an administration command, usually for root', 'a game', 'a file format'], 1, 'Section 8.', 'Section 8 holds system administration commands.')
K.quiz('m', 'An example from a web page fails with "illegal option" on your Mac. Most likely reason?', ['Your Mac is broken', 'macOS uses BSD versions of the tool with different options', 'You need root', 'The file is missing'], 1, 'GNU versus BSD.', 'Check the local man page, the BSD tool may spell the option differently.')
K.quiz('h', 'apropos finds nothing on a brand new server. What helps?', ['Reinstall Linux', 'Run sudo mandb to build the index', 'Use help instead', 'Reboot twice'], 1, 'apropos reads a database.', 'mandb builds the index that whatis and apropos read.')
K.quiz('x', 'Which manual section documents fork and open as the kernel provides them?', ['1', '2', '3', '7'], 1, 'System calls.', 'Section 2 is system calls. Section 3 has the C library wrappers like fopen.')

K.calc('e', 'A man page is 480 lines long and your terminal shows 24 lines per screen. How many presses of Space take you from the first screen to the last? (The first screen is already shown.)', '19', 'Count screens, then subtract the one already shown.',
       ['Screens: 480 ÷ 24 = 20.', 'You already see screen 1.', eq('20 − 1 = 19 presses')], check=480 // 24 - 1)
K.calc('e', 'There are 8 standard manual sections. passwd has pages in sections 1 and 5. How many sections have no passwd page?', '6', 'Total minus the ones that have it.',
       ['Sections in all: 8.', 'With passwd: 2.', eq('8 − 2 = 6')], check=6)
K.calc('m', 'Reading the full manual takes 6 minutes, --help takes 1 minute. You look up 25 options this week, and 20 of them are answered by --help alone. If you try --help first and open man only when needed, how many minutes do you spend?', '55', 'Every lookup pays for --help, five also pay for man.',
       ['--help for all 25: 25 × 1 = 25 minutes.', 'man for the 5 that needed it: 5 × 6 = 30 minutes.', eq('25 + 30 = 55 minutes (instead of 150 with man every time)')], check=25 + 5 * 6)
K.calc('m', 'apropos copy returns 12 pages. 7 are in section 1, 2 in section 3, the rest in section 8. How many are admin commands?', '3', 'The rest.',
       ['Section 1 and 3 together: 7 + 2 = 9.', 'Total: 12.', eq('12 − 9 = 3 in section 8')], check=3)
K.calc('m', 'A man page search /size finds 9 matches. You are on match 1. How many presses of n reach the last match?', '8', 'Each n moves one match.',
       ['Matches: 9.', 'Start at 1.', eq('9 − 1 = 8 presses')], check=8)
K.calc('h', 'The first Unix manual was dated November 1971. How many years before the Linux announcement in August 1991 is that, in whole years?', '19', 'Count from November 1971 to August 1991.',
       ['November 1971 to November 1990 is 19 years.', 'November 1990 to August 1991 is 9 more months, less than a year.', eq('19 whole years')], check=19)

K.must('man', 'man COMMAND opens the manual. Space next, b back, /word search, n next match, q quit.')
K.must('Sections', '1 commands, 2 system calls, 3 library, 5 file formats, 7 overviews, 8 admin. man 5 passwd picks a section.')
K.must('Searching', 'apropos word (man -k) finds pages by description, whatis gives one line. mandb builds the index.')
K.must('Quick help', 'COMMAND --help for options, help BUILTIN for bash builtins, --version before trusting a web answer.')
K.must('Read errors', 'command not found, No such file or directory, Permission denied and Is a directory each point to a clear first step.')

T = K.topic(
    slug='getting-help', topic='getting-help',
    step=(1, 'Meet Unix and Linux', 'lx-basics-1', 'What an operating system is, where Unix and Linux came from, the terminal and the shell, and how to ask the system for help.', 'Beginner'),
    title='Getting help: man, --help and friends', short='Getting help', badge='1.3', minutes=25, added='2026-11-23',
    lead='Learn to answer your own questions: read manual pages, use their sections, search the manual, get quick help from --help and help, and turn error messages into fixes.',
    desc='man pages and the less pager, SYNOPSIS notation, manual sections 1 to 8, man -k and apropos, whatis, --help and --version, the help builtin, info and tldr, reading common error messages and a routine for getting unstuck.',
    summary='man pages, manual sections, apropos and whatis, --help, help for builtins, info and tldr, and reading error messages.',
    keywords=['man', 'man page', 'apropos', 'whatis', 'help', '--help', 'info', 'tldr', 'manual sections', 'error messages'],
    recap='<p>man COMMAND for the full manual, COMMAND --help or help BUILTIN for a reminder, apropos to find a command by what it does, and always read the error message first.</p>')
