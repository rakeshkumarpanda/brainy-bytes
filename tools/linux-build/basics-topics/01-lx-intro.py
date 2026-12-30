# Foundations 1.1: what an operating system is, the story of Unix and Linux, kernel and user space, distributions,
# where to practise. Sources: The Open Group (UNIX trademark, Single UNIX Specification), IEEE Std 1003.1 (POSIX),
# kernel.org, the TOP500 list (November 2017 onwards all systems run Linux), Linus Torvalds' comp.os.minix post of
# 25 August 1991, the GNU project announcement of 27 September 1983, Ubuntu release cycle pages, Microsoft WSL docs.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk

K = Kit()

K.lesson('os', 'What an operating system does', f'''
<h3>The caretaker nobody sees</h3>
<p>In a large block of flats in Gdynia live ninety families. Water comes out of the tap, the lift arrives when somebody presses the button, the bins are emptied, and nobody has a key to anybody else&rsquo;s flat. Most of the people who live there have never thought about why this works. Behind it there is a caretaker. He knows where the pipes run, decides who may use the laundry room at what time, and keeps the keys to the cellar.</p>
<p>If he stopped tomorrow, nothing would happen for one hour. After a day two families would be arguing about the laundry room. After a week somebody would open the wrong valve, and the third floor would be without water.</p>
<p>A computer is such a building. Inside it there is a processor that calculates very quickly, memory that remembers things for a short time, a disk that keeps files even without power, and also a screen, a keyboard and a network card. None of these parts knows that others exist too. And in this building live many tenants: the browser, the music, the chat program, the clock in the corner.</p>
<p>The caretaker is called the operating system. It is the program that starts first, stays until the end, and distributes everything the building has.</p>
{table(['Part of the computer', 'What the operating system does with it', 'An everyday example'], [
    ['Processor (CPU)', 'Gives every running program a short turn, thousands of times a second', 'Music keeps playing while you type a message'],
    ['Memory (RAM)', 'Gives each program its own space and stops programs reading each other', 'A crashed game does not break your browser'],
    ['Disk', 'Organises bytes into files and folders', 'Your photos are still there after a restart'],
    ['Devices', 'Talks to the keyboard, screen, printer and network card through drivers', 'A new mouse works as soon as you plug it in'],
    ['Users', 'Checks who you are and what you may touch', 'Your brother cannot read your files on a shared laptop']])}
<p>Go through the first row slowly, because it contains something surprising. A processor can only do a small number of things at once, usually one per core. A laptop with eight cores nevertheless has three hundred programs running. The operating system lets each of them work for a few thousandths of a second, then it is the next one&rsquo;s turn, and then the next. This goes so quickly that the music does not stutter while you type. It is like a very fast card player who plays at twenty tables at the same time, and at each table the people think they have the player to themselves.</p>
<p>The last row matters most for this course. Linux was built from the beginning for computers on which several people work. That is why it always asks two questions: who are you, and may you do this? You will meet these questions in almost every chapter.</p>
<p>Windows, macOS, Android and iOS are operating systems too. This subject is about the Unix family, to which Linux and macOS belong, and above all about Linux itself. It is the system that you will meet on servers, in the cloud, in telephones, and in almost every company that writes software.</p>
{scene('your phone', '<p>If you have an Android phone, you already use Linux every day. Android is built on the Linux kernel. When you open a camera app, the Linux kernel is the part that talks to the camera chip and hands the picture to the app.</p>')}
''', kw=['operating system', 'OS', 'kernel', 'CPU', 'memory', 'drivers', 'Android'])

K.lesson('story', 'The story of Unix and Linux', f'''
<h3>A recipe that was allowed to travel</h3>
<p>In some families there is a recipe that nobody may see. The grandmother takes it with her, and afterwards nobody can bake the cake any more. In other families the recipe is written on a card, copied, passed on to neighbours, improved with a little more lemon, and after fifty years people whose names nobody knows are baking it in three countries.</p>
<p>The history of Unix and Linux is the history of the second kind of recipe.</p>
<p>It begins in 1969 at Bell Labs, the research laboratory of the American telephone company AT&T. Ken Thompson and Dennis Ritchie wanted a simple and friendly system for people who write programs. They built it on an old PDP-7 computer that nobody needed any more. They called it Unix.</p>
<p>In 1973 they did something unusual. They rewrote it, this time in the language C, which Ritchie had invented. Up to then an operating system had been written in the language of one particular machine. If a new machine came, everything had to be written again. In C the text could stay the same, and only had to be translated for the new machine. It was as if they had written the recipe in grams instead of in &ldquo;three of grandmother&rsquo;s blue cups&rdquo;.</p>
<p>In this way Unix could travel. The University of California in Berkeley received a copy and made its own version of it, called BSD. Companies built their own too. After fifteen years there were so many versions that programs from one often did not run on another. So in 1988 the first POSIX standard appeared, a list of what every system of this kind must be able to do.</p>
<p>There was only one difficulty. The original recipe belonged to a company. In 1983 Richard Stallman announced that he wanted to build a completely free system, which everybody would be allowed to use, read, change and pass on. He called it GNU. By 1991 there was a compiler, a shell and most of the tools. Only the heart was missing, the kernel.</p>
<p>On 25 August 1991 a student in Helsinki, twenty one years old, wrote a message to a group on the internet. He was making a free operating system, &ldquo;just a hobby, won&rsquo;t be big and professional like gnu&rdquo;. His name was Linus Torvalds. In September he published version 0.01, and in 1992 he put it under the licence of the GNU project. The heart had been found, and it fitted into the body that was waiting for it.</p>
{play('lx-timeline')}
<p>In the animation you type in a year, and the journey stops there. Try 1990. Unix is already twenty one years old, and Linux does not exist. Then try 2008 and look at what else is in the row. The step from the hobby of a student to the telephone in your pocket took seventeen years.</p>
{table(['Name', 'What it is'], [
    ['UNIX (in capitals)', 'A trademark of The Open Group. Only systems that pass its tests (the Single UNIX Specification) may use the name. macOS is one of them.'],
    ['Unix-like', 'Any system that behaves like Unix, certified or not. Linux and FreeBSD are Unix-like.'],
    ['POSIX', 'The IEEE standard (IEEE 1003.1) for the commands, shell and C functions a Unix-like system offers. A POSIX shell script runs on Linux, macOS and BSD.'],
    ['Linux', 'Strictly, only the kernel that Linus Torvalds started. In daily speech, the whole system built on it.'],
    ['GNU/Linux', 'The name the Free Software Foundation prefers for the whole system, because most of the tools come from GNU.']])}
<p>These five names are often mixed up, even by people who work with them every day. The easiest way to keep them apart is this: UNIX in capital letters is a protected name that you have to earn by passing tests. POSIX is the list of requirements. Linux in the strict sense is only the kernel, and in daily speech it is the whole system. Nobody will correct you if you say Linux and mean everything. But if somebody says &ldquo;Linux is only the kernel&rdquo;, they are right too.</p>
{note('Linux is not Unix code. Linus wrote the kernel from scratch. It is called Unix-like because it follows the same ideas and the POSIX standard.', 'exam')}
''', kw=['history', 'Bell Labs', 'Ken Thompson', 'Dennis Ritchie', 'C language', 'BSD', 'POSIX', 'GNU', 'Richard Stallman', 'Linus Torvalds', 'GPL', 'Single UNIX Specification'])

K.lesson('layers', 'Kernel, shell and tools: the layers of Linux', f'''
<h3>You do not walk into the kitchen</h3>
<p>In a good restaurant you sit at a table. You say to the waiter what you would like. He writes it down in short words and takes it to the kitchen. The kitchen has the stove, the knives and the cold store. After a while the waiter comes back with a plate. You have never seen the stove, and you may not touch it either. That is not unkind. Forty guests at one stove would be a catastrophe.</p>
<p>A Linux system is built in the same way. There are layers, and each one speaks only to its neighbour.</p>
{table(['Layer', 'What it is', 'Examples'], [
    ['Hardware', 'The real parts', 'CPU, memory, disk, network card'],
    ['<b>Kernel</b>', 'The core program that controls the hardware. It starts first, never stops, and is the only part allowed to touch devices directly', 'The Linux kernel, with its drivers'],
    ['System libraries', 'Ready made functions programs call to ask the kernel for help', 'glibc, the GNU C library, or musl on Alpine'],
    ['<b>Shell</b> and tools', 'The programs you type commands into, and the small commands themselves', 'bash, zsh, ls, cp, grep from GNU coreutils and friends'],
    ['Applications', 'Everything else', 'Browsers, databases, web servers, games']])}
<p>At the very bottom is the real hardware. Directly above it is the kernel. It is the kitchen, and it alone may touch the devices. Your programs sit in the dining room. In the technical language the two rooms are called kernel space and user space, and the wall between them is not only an agreement. The processor itself enforces it. A program from the dining room that tries to reach the stove directly is stopped by the hardware.</p>
<p>If a program wants something, it places an order. Such an order is called a system call. &ldquo;Please open this file.&rdquo; &ldquo;Please give me more memory.&rdquo; &ldquo;Please send this to that computer.&rdquo; The kernel looks at who is asking, checks whether it is allowed, does the work and brings back the result.</p>
<p>From this follows something that you use every day without knowing it. If a program goes completely mad, then one table in the dining room has turned over. The other guests go on eating. The kitchen is untouched. That is why a crashed browser does not take your whole computer with it.</p>
{play('lx-layers')}
<p>Type <code>ls</code> in the animation and go through it step by step. Count how many stations there are between your finger and the disk. Then try <code>date</code>. The way is the same, but at the bottom it does not ask the disk, it asks the clock. And with <code>whoami</code> it is enough to look in memory. The stations always stay the same, only the last one changes.</p>
{sample('Ask an Ubuntu 24.04 machine about itself', '''uname -s
uname -r
head -3 /etc/os-release''', out=['Linux', '6.8.0-31-generic', 'PRETTY_NAME="Ubuntu 24.04 LTS"\nNAME="Ubuntu"\nVERSION_ID="24.04"'], note='uname -s prints the kernel name and uname -r its version: 6.8.0-31-generic is the kernel Ubuntu 24.04 first shipped with, and updates raise the last numbers. /etc/os-release names the distribution, the layer of tools around the kernel. Your own machine prints its own versions.')}
<p>The kernel has a number, and so does the distribution, and these are two different numbers. This confuses many people at first. In the box you see an Ubuntu 24.04 with a kernel 6.8. The first number tells you which package of tools you have, the second which heart beats inside it. At the end of 2026 the newest kernel is 7.4, and Ubuntu 26.04 was delivered with 7.0. Your own computer will show something different, and that is all right.</p>
{deep('Why a kernel version looks like 6.8.0', '<p>Linux versions are written major.minor.patch, for example 6.8.0. Since Linux 3.0 in 2011 the first number has no special meaning: Linus moves it up when the second number grows large. A new minor version comes out about every nine or ten weeks. Distributions add their own suffix, so Ubuntu shows something like 6.8.0-45-generic.</p>')}
''', kw=['kernel', 'user space', 'kernel space', 'system call', 'glibc', 'shell', 'coreutils', 'uname', 'os-release', 'kernel version'])

K.lesson('distros', 'Distributions: many flavours, one kernel', f'''
<h3>The same flour, different bakeries</h3>
<p>In a town there are six bakeries. All of them buy flour from the same mill. Nevertheless the bread tastes different everywhere. One bakes only three kinds, always the same ones, and has done so for forty years. The second has something new in the window every week. The third delivers to hospitals and promises in writing that the bread will be exactly the same in ten years. The fourth sells tiny rolls for people who have to carry everything themselves.</p>
<p>The mill is the Linux kernel. The bakeries are the distributions. Nobody installs only a kernel, just as nobody eats flour. A distribution takes the kernel, adds the tools, a program for installing software, perhaps a desktop, tests everything together and looks after it for years.</p>
{table(['Distribution', 'Family and package tool', 'Release style', 'Good for'], [
    ['Ubuntu', 'Debian family, apt and .deb files', 'A new version every six months, a Long Term Support (LTS) version every two years with five years of standard support', 'Beginners, cloud servers, desktops'],
    ['Debian', 'apt and .deb', 'Stable releases about every two years', 'Servers that must never surprise you'],
    ['Fedora', 'Red Hat family, dnf and .rpm files', 'About every six months, new software early', 'Developers who want the latest tools'],
    ['Red Hat Enterprise Linux (RHEL), Rocky, AlmaLinux', 'dnf and .rpm', 'Major versions supported for ten years', 'Companies, banks, government'],
    ['Arch Linux', 'pacman', 'Rolling: always updating, no big versions', 'People who want to build and understand every piece'],
    ['Alpine Linux', 'apk, musl C library', 'Small fixed releases', 'Containers, because a base image is only a few megabytes']])}
<p>The second column, &ldquo;package tool&rdquo;, is what you will notice most in daily life. On Ubuntu and Debian you install a program with <code>apt</code>, on Fedora and Red Hat with <code>dnf</code>, on Alpine with <code>apk</code>. The idea is the same everywhere. The word is different.</p>
<p>The third column answers a question of character. Some people want everything to be as new as possible. Others want nothing to change unless it has to. Neither is better. On your own laptop new things are fun. On the computer that controls the payments of a hospital they are a risk. For this second group there are the versions with long support, called LTS for Long Term Support. For five years they get repairs, but no surprises.</p>
{play('lx-distro')}
<p>Choose a need in the animation, such as a tiny container, and see who is left. Then choose the web server. Suddenly there are several good answers, and that is how it is in reality too. If you do not know what to take, take Ubuntu in the newest LTS version. Not because it is the best at everything, but because you will find the most instructions for it.</p>
{note('An Ubuntu version number is the year and month of its release. 24.04 means April 2024. LTS versions come out in April of even years: 22.04, 24.04, 26.04.', 'tip')}
{note('Learn the commands, not the distribution. ls, grep and chmod work the same everywhere. Only the package tool (apt, dnf, pacman, apk) changes between families.', 'tip')}
<p>A small example of how the bakeries develop: Ubuntu has replaced many of the old small tools with new versions written in the language Rust. In version 26.04 <code>ls</code>, <code>cat</code> and most others come from this new set, and <code>sudo</code> is a new one too. For you hardly anything changes, because the commands have the same names and the same options. This is what a common standard is good for. The baker has a new oven, and the roll still looks like a roll.</p>
''', kw=['distribution', 'distro', 'Ubuntu', 'Debian', 'Fedora', 'RHEL', 'Arch', 'Alpine', 'LTS', 'rolling release', 'apt', 'dnf', 'pacman', 'apk'])

K.lesson('practice', 'Where you can practise, and your first commands', f'''
<h3>You learn to swim in the water</h3>
<p>There are people who have read three books about swimming. They know how to hold their arms. When they are standing at the edge of the pool, it helps them very little. And there are children who have never read anything and simply go in where it is shallow.</p>
<p>This course has a shallow end. On every page there is a practice shell, a small pretended Linux in the page itself. Nothing in it can break. If you delete everything, you reload the page.</p>
<p>For later, when you want to go into deeper water, here are the ways to a real Linux.</p>
{table(['You have', 'How to get a Linux shell'], [
    ['Windows 10 or 11', 'Open PowerShell as administrator and run <code>wsl --install</code>. It installs the Windows Subsystem for Linux with Ubuntu. After a restart, open Ubuntu from the Start menu.'],
    ['macOS', 'Open the Terminal app. macOS is a certified UNIX and its default shell has been zsh since macOS Catalina (10.15). Most commands here work, but macOS uses BSD versions of tools, so a few options differ from GNU Linux.'],
    ['Any computer', 'Install VirtualBox or another virtual machine app and run Ubuntu inside it. Nothing on your real system changes.'],
    ['A browser only', 'The practice shell on every page of this subject. It is a pretend Linux inside the page, made for learning, so it is safe to try anything.'],
    ['A Raspberry Pi or an old laptop', 'Install Raspberry Pi OS or Ubuntu on it and learn on real hardware.']])}
<p>If you have Windows, the first row is the quickest way. One command, a restart, and beside your Windows there is a real Ubuntu. If you have a Mac, you already have a relative of it on board and only have to open the program Terminal.</p>
<p>Now your first five commands. Read each one aloud before you look at the answer.</p>
{run('Your first five commands, run for real', '''whoami
pwd
ls
date -u -d '2026-11-23 09:30'
echo "Hello, Linux"''', note='whoami prints your user name, pwd the folder you are in, ls the files in it. date prints a date (here a fixed one, so the page always shows the same text). echo prints whatever you give it.')}
<p>You have just had a conversation. <code>whoami</code>: who am I. <code>pwd</code>: where am I standing, from &ldquo;print working directory&rdquo;. <code>ls</code>: what is lying around here, from &ldquo;list&rdquo;. <code>date</code>: what time is it. <code>echo</code>: say this back to me. Five short questions, five short answers. There are no menus, no windows and no question whether you are sure.</p>
<p>The words are so short because in 1970 people typed on machines that printed every letter on paper, slowly and loudly. Whoever typed <code>ls</code> instead of <code>list</code> saved time a hundred times a day. The habit has remained.</p>
<p>Now it is your turn. Type the commands yourself, and do not copy them. The fingers learn differently from the eyes.</p>
{lab('Your first visit', [
    ('Find out who you are logged in as.', 'whoami', [{'cmd': r'^\s*whoami'}, {'out': 'learner'}]),
    ('Print the folder you are standing in.', 'pwd', [{'cmd': r'^\s*pwd'}, {'out': '^/home/learner$'}]),
    ('List the files in this folder.', 'ls', [{'cmd': r'^\s*ls\b'}, {'out': 'notes.txt'}]),
    ('Ask the kernel its name and version with all details.', 'uname -a', [{'cmd': r'uname\s+-a'}]),
    ('Read the file that names the distribution: <code>/etc/os-release</code>.', 'cat /etc/os-release', [{'cmd': r'cat\s+/etc/os-release'}, {'out': 'Practice Linux'}]),
    ('Make the computer greet you with echo.', 'echo "Hello, Linux"', [{'cmd': r'^\s*echo\s+\S'}])])}
{note('Commands are case sensitive. <code>ls</code> works, <code>LS</code> gives "command not found". File names are case sensitive too: notes.txt and Notes.txt are two different files.', 'warn')}
<h3>A second example: the old laptop of the choir</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kuressaare on the island of Saaremaa a choir owns a laptop from 2014. With each update it became slower, and in the end it took nine minutes to start. The choir wanted to throw it away. Maret, who sings alto and works at the harbour office, asked whether she could have it for one weekend.</p>
<p>She copied the sheet music onto a stick, downloaded Linux Mint, wrote it onto a second stick, and tried it out from there without changing anything on the laptop. That is possible with many distributions: the system runs from the stick, and you can look around first. The sound worked, the printer too. So she installed it.</p>
<p>After that the laptop started in forty seconds. It had not become younger. It now simply had a caretaker who used less room himself.</p>
<p>In the rehearsal the conductor asked where the Start button was. Maret showed him. After ten minutes he had opened his sheet music, and nobody talked about it any more. That is perhaps the best thing that can be said about an operating system.</p>
''', kw=['WSL', 'wsl --install', 'macOS Terminal', 'zsh', 'virtual machine', 'whoami', 'pwd', 'ls', 'date', 'echo', 'case sensitive'])

K.lesson('levels', 'The Unix way of thinking, from school to research', f'''
<h3>A box of building bricks and a finished castle</h3>
<p>As a child you may have received two kinds of presents. One was a finished plastic castle. It was beautiful, and after a week you had seen everything. The other was a box of bricks. With this you built a castle, then a ship, then something for which there was no name.</p>
<p>Many large programs are finished castles. Unix has taken the other way from the beginning. It consists of hundreds of small bricks, and each can do only one thing. <code>sort</code> sorts. <code>wc</code> counts. <code>grep</code> searches. By itself each is almost laughably simple. But all of them have the same kind of studs on top and holes below, so that they fit together.</p>
<p>Doug McIlroy, who invented the pipes of Unix, put it into three sentences. Write programs that do one thing and do it well. Write programs to work together. Write programs to handle text streams, because that is a universal interface.</p>
{table(['Unix idea', 'What it means', 'Where you will see it'], [
    ['Small tools', 'Each command does one job, for example sort only sorts', 'ls, sort, wc, grep'],
    ['Pipes join tools', 'The output of one command becomes the input of the next', '<code>sort fruits.txt | uniq -c</code>'],
    ['Text everywhere', 'Settings, logs and data are plain text you can read and edit', '/etc/passwd, /var/log, CSV files'],
    ['Everything is a file', 'Devices, processes and even kernel settings appear as files', '/dev/null, /proc/cpuinfo'],
    ['Silence is golden', 'A command that works prints nothing extra', 'cp and mkdir print nothing when they succeed']])}
<p>Take the second row as an example: <code>sort fruits.txt | uniq -c</code>. The first command sorts a list. The vertical line hands the result on. The second counts how often each line occurs. Nobody has ever written a program called &ldquo;count the fruit in my list&rdquo;. You have just built it from two bricks, in five seconds.</p>
<p>The last row is the one over which beginners stumble. If you delete a file, Linux says nothing. If you copy one, it says nothing either. That is not impolite. Silence means: it worked. If something goes wrong, you will hear about it.</p>
{ladder(
    '<p>Linux is the boss program inside a computer. It shares the computer between all the apps, keeps everyone’s files safe, and lets you give orders by typing short words like ls (show my files) into a black window called a terminal.</p>',
    '<p>Linux is a free, open source, Unix-like operating system kernel. Together with GNU tools and a package manager it forms a distribution. Users work through a shell, which runs small single purpose programs that can be combined with pipes, following the Unix philosophy and the POSIX standard.</p>',
    '<p>Linux is a monolithic kernel with loadable modules. Processes in user space reach kernel services through system calls, with memory protection by virtual memory and privilege rings. Its interfaces follow POSIX and the Single UNIX Specification closely, so software is portable across Unix-like systems. Distributions differ in libc (glibc, musl), init system, packaging and release model.</p>',
    '<p>Open problems include safer kernel code (the Rust for Linux effort, merged as an experiment in Linux 6.1 in December 2022 and declared a lasting part of the kernel in December 2025), real time behaviour (PREEMPT_RT was merged into the main kernel in Linux 6.12 in 2024), eBPF programs that run safely inside the kernel, scaling to thousands of cores, and studies of the kernel development process itself, one of the largest collaborations in software.</p>')}
{scene('a website you used today', '<p>When you watched a video or searched the web today, your request almost certainly landed on Linux servers. Most of them have no screen at all. Engineers manage them only through a shell over the network, using exactly the commands this subject teaches.</p>')}
<h3>A wrong belief: Linux is only for experts</h3>
<p>It used to be laborious, and the stories from that time are still being told. Today an installation takes twenty minutes, and afterwards there is a desktop with a browser, just as elsewhere. What remains unusual is the black window with the text. But there too, experts do not know everything by heart. They know perhaps forty commands well, and they know how to look up the rest. You already know five.</p>
<h3>What you should take with you</h3>
<ul><li>The operating system distributes processor, memory, disk and devices, and it keeps the users apart.</li><li>Linux in the strict sense is the kernel. With tools and a package manager around it, it becomes a distribution.</li><li>Programs live in user space. If they want something from the hardware, they ask the kernel with a system call.</li><li>The commands are nearly the same everywhere, only the package tool differs.</li><li>Small tools that fit together are the basic idea of Unix. Silence means success.</li></ul>
<p>Something for today: look for Linux around you for one day. The telephone with Android, the router at home, perhaps the television, the ticket machine, the screen at the airport when it has just crashed. Write down three things where you suspect it, and check one of them on the internet. After that you will see your surroundings a little differently.</p>
''', kw=['Unix philosophy', 'Doug McIlroy', 'do one thing well', 'pipes', 'everything is a file', 'text streams', 'Rust for Linux', 'eBPF', 'PREEMPT_RT'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What is the main job of an operating system?', ['Drawing pictures', 'Managing the hardware and sharing it between programs and users', 'Browsing the web', 'Writing programs for you'], 1, 'It is the manager of the computer.', 'It shares the CPU, memory, disk and devices, and keeps users and programs apart.')
K.quiz('e', 'Who started writing Linux, and in which year?', ['Ken Thompson in 1969', 'Linus Torvalds in 1991', 'Richard Stallman in 1983', 'Dennis Ritchie in 1973'], 1, 'A student in Helsinki.', 'Linus Torvalds announced his hobby kernel on 25 August 1991.')
K.quiz('e', 'Where was Unix created?', ['Microsoft', 'Bell Labs at AT&T', 'Apple', 'The University of Helsinki'], 1, 'A phone company research lab.', 'Ken Thompson and Dennis Ritchie created Unix at Bell Labs in 1969.')
K.quiz('e', 'Which of these uses the Linux kernel?', ['Android', 'iOS', 'Windows 11', 'MS-DOS'], 0, 'Phones.', 'Android is built on the Linux kernel. iOS is built on Apple\'s own Darwin system.')
K.quiz('m', 'Why was rewriting Unix in C in 1973 so important?', ['C is faster than machine code', 'The system could be moved to other computers by recompiling it', 'C was the only language', 'It made Unix free'], 1, 'Portability.', 'Written in a high level language, Unix could be ported instead of rewritten for every machine.')
K.quiz('m', 'What is a Linux distribution?', ['Another name for the kernel', 'The kernel plus tools, a package manager and updates, tested together', 'A paid version of Linux', 'A kind of virus'], 1, 'A complete package.', 'Ubuntu, Fedora and Debian all ship the Linux kernel with GNU tools, package managers and their own choices.')
K.quiz('m', 'A program wants to read a file. How does it get the data?', ['It reads the disk directly', 'It makes a system call and the kernel reads the disk', 'It asks the shell', 'It asks the BIOS'], 1, 'Only one layer may touch the hardware.', 'Programs in user space ask the kernel through system calls such as read.')
K.quiz('m', 'Which standard describes the shell and commands common to Unix-like systems?', ['ISO 9001', 'POSIX (IEEE 1003.1)', 'HTML5', 'TCP/IP'], 1, 'IEEE published it in 1988.', 'POSIX lets the same scripts and C programs work across Linux, BSD and macOS.')
K.quiz('m', 'You typed LS and got "command not found". Why?', ['ls is not installed', 'Linux commands are case sensitive', 'You need sudo', 'The terminal is broken'], 1, 'Capital letters matter.', 'The command is ls in lower case. LS is a different name that does not exist.')
K.quiz('h', 'What does Ubuntu 22.04 tell you?', ['Version 22, patch 4', 'Released in April 2022, and it is an LTS because it came in April of an even year', 'Released on 22 April', 'The 22nd build of version 4'], 1, 'Year and month.', 'Ubuntu numbers are YY.MM. LTS releases come every April of an even year.')
K.quiz('h', 'Which name may only be used by systems certified by The Open Group?', ['Linux', 'UNIX', 'POSIX', 'GNU'], 1, 'A trademark.', 'UNIX is a trademark. Certified systems such as macOS may use it. Linux is Unix-like.')
K.quiz('h', 'A shell script uses only POSIX features. Where will it most likely run unchanged?', ['Only on Ubuntu', 'On Linux, macOS and the BSDs', 'Only on Windows', 'Only on the computer that wrote it'], 1, 'That is the point of a standard.', 'POSIX scripts are portable across Unix-like systems.')
K.quiz('x', 'Which statement about Linux and GNU is accurate?', ['Linux contains Bell Labs Unix code', 'The Linux kernel plus GNU tools make a complete free system, which is why some call it GNU/Linux', 'GNU is a Linux distribution', 'GNU was started after Linux'], 1, 'Dates: GNU 1983, Linux 1991.', 'GNU provided the compiler, shell and tools, and Linux provided the missing kernel.')
K.quiz('x', 'Since Linux 3.0, what does a jump in the first version number (for example 5.19 to 6.0) mean?', ['A complete rewrite', 'Nothing special, the minor number had grown large', 'A new license', 'That old programs stop working'], 1, 'Linus said the numbers are just numbers.', 'Linux does not break user space between versions. The major number moves when the minor number gets big.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Unix was started in 1969 and Linux in 1991. How many years apart is that?', '22', 'Subtract the years.',
       ['Linux year: 1991.', 'Unix year: 1969.', eq('1991 − 1969 = 22 years')], check=1991 - 1969)
K.calc('e', 'Ubuntu ships an LTS every two years. 24.04 is an LTS. Which year does the next LTS come out? Give the year, for example 2030.', '2026', 'Add two years.',
       ['The LTS of 24.04 came out in 2024.', 'The next one is two years later.', eq('2024 + 2 = 2026, called 26.04')], check=2026)
K.calc('e', 'Ubuntu 24.04 LTS has five years of standard support from April 2024. In which year does it end? ', '2029', 'Add five years.',
       ['Release: April 2024.', 'Support: five years.', eq('2024 + 5 = 2029')], check=2029)
K.calc('m', 'Unix time counts seconds from 1 January 1970 00:00 UTC. How many seconds are in one day?', '86400', 'Hours times minutes times seconds.',
       ['One day has 24 hours.', 'One hour has 60 minutes of 60 seconds each: 3,600 seconds.', eq('24 × 3,600 = 86,400 seconds')], check=24 * 3600)
K.calc('m', 'Old systems stored Unix time in a signed 32 bit number. The biggest value is 2³¹ − 1. What is that number?', '2147483647', '2 to the power 31 is 2,147,483,648.',
       ['A signed 32 bit number keeps one bit for the sign, so 31 bits hold the value.', '2³¹ = 2,147,483,648.', eq('2³¹ − 1 = 2,147,483,647 seconds')], check=2 ** 31 - 1)
K.calc('h', 'How many whole days after 1 January 1970 does a signed 32 bit time run out? Divide 2,147,483,647 seconds by 86,400 and drop the fraction.', '24855', 'Whole days only.',
       ['Seconds available: 2,147,483,647.', 'Seconds per day: 86,400.', eq('2,147,483,647 ÷ 86,400 = 24,855.13'), 'So the counter runs out 24,855 days later, on 19 January 2038 at 03:14:07 UTC. This is the Year 2038 problem. Modern Linux uses 64 bit time.'], check=2147483647 // 86400)
K.calc('h', 'A new Linux minor version comes out about every 9 weeks. About how many releases is that per year? Round down.', '5', '52 weeks in a year.',
       ['A year has 52 weeks.', 'One release every 9 weeks.', eq('52 ÷ 9 = 5.8, so about 5 full release cycles a year')], check=52 // 9)

# ---------------------------------------------------------------- summary
K.must('Operating system', 'The manager of the computer: it shares the CPU, memory, disk and devices between programs and users.')
K.must('Unix and Linux', 'Unix: Bell Labs, 1969, rewritten in C in 1973. Linux: a free Unix-like kernel by Linus Torvalds, 1991, licensed under the GPL.')
K.must('Layers', 'Hardware, kernel (kernel space), libraries, shell and tools, apps (user space). Programs ask the kernel for help with system calls.')
K.must('Distributions', 'Kernel plus GNU tools plus a package manager. Debian family uses apt, Red Hat family uses dnf. Commands are the same everywhere.')
K.must('Standards and names', 'POSIX (IEEE 1003.1) keeps Unix-like systems compatible. UNIX is a trademark for certified systems such as macOS.')
K.must('Case matters', 'Commands and file names are case sensitive: ls is not LS, notes.txt is not Notes.txt.')

T = K.topic(
    slug='what-is-linux', topic='what-is-linux',
    step=(1, 'Meet Unix and Linux', 'lx-basics-1', 'What an operating system is, where Unix and Linux came from, the terminal and the shell, and how to ask the system for help.', 'Beginner'),
    title='Meet Unix and Linux', short='Meet Unix and Linux', badge='1.1', minutes=35, added='2026-11-23',
    lead='Find out what an operating system does, how Unix was born at Bell Labs and Linux in a student\'s bedroom, how the kernel, shell and tools fit together, and where you can start typing commands today.',
    desc='What an operating system is, the history of Unix, GNU and Linux, POSIX and the UNIX trademark, kernel space and user space, system calls, distributions and package families, WSL and other ways to practise, and the Unix philosophy.',
    summary='Operating systems, the story of Unix and Linux, kernel and user space, distributions, where to practise, first commands and the Unix philosophy.',
    keywords=['what is linux', 'unix', 'operating system', 'kernel', 'distribution', 'ubuntu', 'posix', 'gnu', 'linus torvalds', 'wsl', 'unix philosophy'],
    recap='<p>Linux is a free Unix-like kernel. With GNU tools and a package manager it becomes a distribution. Programs live in user space and ask the kernel for help with system calls. The same commands work on every distribution.</p>')
