# Foundations 1.1: what Go is and why it exists. Checked against go.dev/doc/faq (designed at Google in 2007 by Robert
# Griesemer, Rob Pike and Ken Thompson, open sourced 10 November 2009), go.dev/blog/go1 (Go 1, 28 March 2012, and the
# Go 1 compatibility promise), go.dev/doc/devel/release (a major release every six months, each supported until two
# newer major releases exist), go.dev/blog/go1.18 (generics, March 2022), go.dev/blog/go1.27 (19 August 2026) and the
# project pages of Docker, Kubernetes, Terraform and Prometheus (all written in Go).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task, sh

chapter('go-intro')
K = Kit()

K.lesson('what', 'What Go is', f'''
<h3>Three people and a coffee that went cold</h3>
<p>In 2007 three engineers at Google are waiting. They have changed a few lines in a large C++ program, and now the computer has to translate all of it again. This takes about three quarters of an hour. One can fetch a coffee in that time, drink it, and fetch another one. And this happens several times a day, to thousands of people.</p>
<p>While waiting they talk. Robert Griesemer, Rob Pike and Ken Thompson have between them decades of experience with programming languages. Thompson had built the first Unix around 1970. They write on a whiteboard what annoys them. The language that is fast is so complicated that nobody knows all of it. The one that is easy to read is slow. And neither of them was made for computers with many processor cores or for programs that spend all day talking to other programs over a network.</p>
<p>What came of this conversation is Go. On 10 November 2009 it was given to the world, free and with its complete source code.</p>
{wwh('Go (often called Golang because its website was golang.org) is a simple, fast, compiled programming language with built in support for doing many things at the same time.',
     'Big companies needed to build fast, reliable servers quickly, with large teams, and keep them easy to read for years. Older languages were either fast but complex (C++) or simple but slow (Python).',
     'You write plain .go text files. The go command compiles them into one native program. A small runtime inside that program runs goroutines (very light threads) and cleans memory for you with a garbage collector.')}
<h3>What the three wanted</h3>
<p>You understand a language best if you know which problem it was meant to solve. There were three wishes on the whiteboard.</p>
<p>It should translate quickly, so that nobody waits any longer. It should be small, so that somebody who is new in a team can read the code of all the others after a few weeks. And it should make it easy to do many things at once, since a modern server talks to thousands of people at the same time.</p>
<p>Nearly every peculiarity of Go that you will meet comes from one of these three wishes. If something in this subject seems strange to you, why does the program refuse to start only because of one unused variable, why are there so few ways of doing the same thing, then think back to the three people with the cold coffee.</p>
{scene('a tiffin delivery service', '<p>Think of the dabbawalas of Mumbai. Thousands of lunch boxes move at the same time, each person does one simple job, they pass boxes along clear routes, and almost nothing gets lost. Go was designed for software that works like that: many small workers (goroutines) passing data along clear routes (channels), with simple rules everyone can follow.</p>')}
<h3>Relating the lunch boxes to Go</h3>
<p>The picture with the dabbawalas goes further than it seems at first. In Mumbai about 5,000 men carry close to 200,000 lunch boxes every working day. None of them sees the whole. One collects in a street, one sorts at the station, one rides the train, one delivers in an office block. Each has one simple job and hands over at a fixed place.</p>
<p>In Go the men are called goroutines, and the places where they hand something over are called channels. A program with a hundred thousand goroutines is nothing unusual. That it does not become a mess is due to the same reason as in Mumbai: simple jobs, clear handover points. You will spend a whole section on this. For now it is enough that you have the picture.</p>
{note('Go is the name of the language. Golang is only a nickname that helps web searches. Both mean the same thing.', 'tip')}
''', kw=['Go', 'Golang', 'Google', 'Rob Pike', 'Ken Thompson', 'Robert Griesemer', 'compiled language'])

K.lesson('why', 'Why people choose Go', f'''
<h3>The food truck and the restaurant</h3>
<p>Somebody wants to sell food at a festival. A restaurant would have to rent a building there, connect the gas, put in a cold room, hire people. A food truck drives onto the meadow, opens the flap and begins. Everything that it needs is inside.</p>
<p>A program in Python or Java is the restaurant. Before it can run on another computer, something has to be there already: the right version of Python with the right packages, or a Java machine. A Go program is the food truck. It is one single file. You copy it onto a computer and start it. Not even Go has to be installed there.</p>
<p>This sounds like a small thing. For people who have to look after 400 servers it is the reason why they love Go. No &ldquo;it works on my machine&rdquo;. No package that is there in version 2 instead of version 3.</p>
{table(['Strength', 'What it means for you', 'Real example'], [
    ['Fast builds', 'Change, build and run in seconds', 'Large services rebuild in seconds instead of minutes'],
    ['One static binary', 'Copy one file to a server or container', 'Docker images of a few megabytes'],
    ['Small language', 'About 25 keywords, one way to format code (gofmt)', 'Code reviews focus on logic, not style'],
    ['Built in concurrency', 'goroutines and channels in the language itself', 'Kubernetes watches thousands of objects at once'],
    ['Big standard library', 'HTTP, JSON, crypto, testing included', 'A web API with no third party packages'],
    ['Stable for years', 'Go 1 compatibility promise since 2012', 'Code from 2012 still builds today']])}
<h3>Going through the table</h3>
<p>Fast builds: you know why. In everyday life this means that you try something out, see the result after a second, and try out the next thing. If it took a minute, you would try less.</p>
<p>Small language: Go has 25 keywords. A keyword is a word that the language itself has taken, such as <code>if</code>, <code>for</code> or <code>func</code>. C++ has over 90. And there is one program, <code>gofmt</code>, that gives all Go code in the world the same layout. In other languages teams argue for whole afternoons about where a bracket belongs. In Go this argument does not exist. This was one of the best decisions of all, and it has nothing to do with speed.</p>
<p>Standard library: this is what is already in the box. A web server, reading and writing JSON, encryption, tests. In many languages you first have to choose one of twelve packages for each of these.</p>
<p>Stable for years: more about this in a moment, it deserves its own section.</p>
{versus('Go next to languages you may know', ['Question', 'Python', 'Java', 'C++', 'Go'], [
    ['How it runs', 'Interpreted', 'JVM bytecode', 'Native', 'Native'],
    ['Speed', 'Slower', 'Fast', 'Fastest', 'Fast'],
    ['Memory cleanup', 'Garbage collector', 'Garbage collector', 'You manage it', 'Garbage collector'],
    ['Concurrency', 'Threads with a lock (GIL), asyncio', 'Threads, virtual threads', 'Threads', 'Goroutines and channels'],
    ['Deploy', 'Python plus packages', 'A JVM plus jar', 'One binary', 'One binary'],
    ['Learning curve', 'Gentle', 'Medium', 'Steep', 'Gentle']],
    'Go sits between Python and C++: much faster than Python, much simpler than C++.')}
<h3>An honest comparison</h3>
<p>Look at the column for Go and then at the others, and you will see that Go does not win in every row. C++ is faster. Python is easier for the first program and has better tools for data and pictures. Java has more libraries for large companies.</p>
<p>Go is second nearly everywhere, and that is precisely its strength. Fast enough, simple enough, safe enough. If one single thing matters to you above everything else, then there is often something better. If you want to build a server that five people will still understand in six years, then there is hardly anything better.</p>
<p>The price for the simplicity is that Go sometimes lets you write more. Where Python has one clever line, Go has a loop with four. You get used to it, and six months later you can still read it.</p>
''', kw=['why Go', 'fast compile', 'static binary', 'concurrency', 'standard library', 'Go vs Python', 'Go vs Java'])

K.lesson('first', 'Your first Go program, line by line', f'''
<h3>Reading a letter for the first time</h3>
<p>If you get a letter from an office, then it always has the same structure. At the top the sender. Then what it is about. Then the actual text. After the third letter you no longer look at the top.</p>
<p>A Go program is like this. The first lines are always nearly the same. So learn them once properly, and after that you can look past them.</p>
{gorun('hello', """
package main

import "fmt"

func main() {
	name := "Asha"
	fmt.Println("Hello,", name)
	fmt.Println("Go is", 2009-2007, "years younger than its idea")
}
""", {1: 'Every Go file starts with its package. A runnable program is always package main.',
      3: 'Bring in the fmt package from the standard library. fmt formats and prints text.',
      5: 'main is where the program starts. It takes no arguments and returns nothing.',
      6: 'A short variable declaration. := makes a new variable and Go works out its type (string) from the value.',
      7: 'Println prints its values with spaces between them and a new line at the end.',
      8: 'Go works out 2009 minus 2007 before printing.'})}
<h3>Going through it line by line</h3>
<p><code>package main</code> is the sender. Every Go file belongs to a package, that is a folder with things that belong together. The name <code>main</code> is special. It says: this is not a box of parts for others, this is a program that one can start.</p>
<p><code>import "fmt"</code> fetches a package from the standard library. fmt stands for format, and it contains everything for printing text. People say &ldquo;fumpt&rdquo;. Without this line Go would not know what Println is supposed to be.</p>
<p><code>func main()</code> is the door. When the program is started, Go goes looking for precisely this function and begins there. If it is finished, the program is over. Everything else in your program only runs because somebody in main calls it.</p>
<p><code>name := "Asha"</code> makes a variable. The sign with the colon and the equals sign means two things at once: make something new with this name, and find out by yourself what kind of thing it is. In quotation marks there is text, so name is a text.</p>
<p>And then Println, &ldquo;print line&rdquo;. You can give it as many things as you like, separated by commas. It puts a space between them and a line break at the end. This is why it says &ldquo;Hello, Asha&rdquo; with a space, although you did not type one anywhere.</p>
<p>In the last line there is a small calculation. Go works out 2009 minus 2007 first and then prints the 2.</p>
<h3>Two things that everybody stumbles over</h3>
<p>The capital letter. It is <code>fmt.Println</code> and not <code>fmt.println</code>. In Go a capital letter at the beginning means &ldquo;others may use this&rdquo;. You will read about this in chapter 1.3.</p>
<p>And the strictness. If you import something and do not use it, the program is not built. The same goes for a variable that nobody looks at. In the first week this is annoying. You only wanted to try something out quickly! After a year you notice that in Go code there is hardly any junk lying around. In a kitchen in which nobody may put down anything that is not needed one can always find the knife.</p>
{note('Go is strict in a helpful way: if you import a package and never use it, or create a variable and never use it, the program does not compile. This keeps code clean.', 'warn')}
''', kw=['hello world', 'package main', 'import', 'func main', 'fmt.Println', 'short variable declaration'])

K.lesson('build', 'How Go turns code into a program', f'''
<h3>The cook who shouts and the cook who writes down</h3>
<p>There are two ways of getting a recipe across to somebody who speaks another language. An interpreter stands next to them and translates each sentence while they cook. This begins at once, and each sentence takes a little longer. Or somebody translates the whole recipe once beforehand and hands over the finished sheet. This takes a moment at the beginning, and after that it goes at full speed.</p>
<p>Python is the interpreter. Go is the translated sheet. Your processor does not understand Go at all. It understands only very simple commands made of numbers, called machine code. The translating is called compiling, and the program that does it is the compiler.</p>
{viz('gobuild')}
<h3>Watching the five jobs</h3>
<p>Play the animation and stop at each step. First Go reads your text and makes a tree out of it, just as in school one took a sentence apart into subject and verb. If a bracket is missing, it ends here.</p>
<p>Then it checks the types. Is somebody adding a number to a text? Is there a function that wants two things and gets three? Is there something unused? In Python you would find such a mistake at two in the morning, when a customer comes to precisely this line. In Go you find it before the program has run for the first time. This step is a large part of the reason why Go programs run so quietly.</p>
<p>Then each package is turned into machine code. What has not changed since last time is taken from a cupboard. This is why the first time takes several seconds and the second often less than one.</p>
<p>At the end everything is joined together: your code, the parts of the standard library that you use, and a small runtime, that is a helper that goes along inside. It distributes the work of the goroutines and clears away what is no longer needed.</p>
<p>Now change the operating system to Windows. The file is called hello.exe. You have built a program for Windows on a computer that has never seen Windows. This is called cross compiling. In many languages this is a weekend. In Go it is two words in front of the command.</p>
{sh(['$ go run hello.go          # compile to a temporary file and run it at once',
     'Hello, Asha',
     '$ go build -o hello .      # make a program file called hello',
     '$ ./hello',
     'Hello, Asha',
     '$ GOOS=windows GOARCH=amd64 go build -o hello.exe .   # a Windows program, built anywhere'])}
<h3>Two commands for two moods</h3>
<p><code>go run</code> is for trying things out. It builds the program somewhere in a temporary place, starts it, and throws it away again. <code>go build</code> is for keeping. Afterwards there is a file lying there that you can give to somebody.</p>
<p>If you wonder about the size, a small program quickly has two megabytes, then this is the runtime and the parts of the library. The food truck has its kitchen with it.</p>
{steps('What the go command does on go build', [
    'Finds every .go file of the package and every package they import.',
    'Parses the text into a syntax tree and reports syntax errors.',
    'Type checks: types, unused imports and unused variables.',
    'Compiles each package to machine code and caches it.',
    'Links everything with the runtime into one executable file.'])}
''', kw=['go build', 'go run', 'compile', 'link', 'cross compile', 'GOOS', 'GOARCH', 'static binary'])

K.lesson('where', 'Where Go is used', f'''
<h3>Behind the wall</h3>
<p>If you switch on the light, you do not see the cables. They are behind the wall, and most people only think of them when something no longer works. Go is mostly behind the wall.</p>
<p>Presumably you have used something today in which Go was at work. Many of the websites that you open run in containers, small sealed boxes for programs. Docker made these popular, and it is written in Go. Somebody has to distribute thousands of such boxes over hundreds of machines and start new ones when one falls over. This is done by Kubernetes, and this is written in Go as well. Whether all of it is still healthy is watched by Prometheus. Go again.</p>
{table(['Area', 'Famous Go projects', 'Why Go fits'], [
    ['Containers and cloud', 'Docker, Kubernetes, containerd, etcd', 'Single binaries, concurrency, fast startup'],
    ['Infrastructure as code', 'Terraform, Pulumi engine, Packer', 'Cross platform command line tools'],
    ['Monitoring', 'Prometheus, Grafana backend, Jaeger', 'Handles many connections at once'],
    ['Web APIs and microservices', 'Payment, ride and chat backends', 'net/http and gRPC, low memory'],
    ['Command line tools', 'GitHub CLI (gh), Hugo, kubectl', 'One file per platform'],
    ['Databases', 'CockroachDB, InfluxDB, Vitess', 'Speed with safe memory']])}
<h3>Why precisely there</h3>
<p>Look for the common thread in the third column. Many connections at once. One file that one can copy anywhere. Starting quickly. These are precisely the wishes from the whiteboard.</p>
<p>It is also a chain. As soon as Docker was in Go and Kubernetes was in Go, it was sensible to write everything around it in Go too, since the building blocks were already there. If somebody works with cloud computing today, then sooner or later they read Go, whether they want to or not. This is a good reason for learning it.</p>
<h3>Where one should not use it</h3>
<p>Do not build a phone app with it, there is Kotlin and Swift for this. Nothing for the page in the browser either, that is where JavaScript is at home. If you want to analyse data and draw charts, take Python, since there everything is ready. And in a pacemaker or in the control of an engine, where something must happen within a millionth of a second, even a very short pause for clearing up is too long. There one uses C or Rust.</p>
<p>A carpenter does not say, &ldquo;My hammer can do everything.&rdquo; He has a hammer for what a hammer is for.</p>
{note('Go is not the best pick for everything. Phone apps, browser front ends, data science notebooks and hard real time systems are usually built with other languages.', 'tip')}
''', kw=['Docker', 'Kubernetes', 'Terraform', 'Prometheus', 'microservices', 'cloud native', 'CLI tools'])

K.lesson('versions', 'Versions and the Go 1 promise', f'''
<h3>The plug that still fits</h3>
<p>In your grandmother&rsquo;s kitchen there is a socket from 1975. You can put a new kettle into it and it works. The people who built the kettle could have invented a nicer plug. They did not, since then a whole country would have had to tear open its walls.</p>
<p>When version 1.0 of Go appeared in March 2012, the makers gave a promise. Whatever is written for Go 1 can also be built with every later Go 1. Programs from 2012 still can be today, 27 versions later.</p>
<p>You only understand how unusual this is if you have experienced the opposite. When Python went from 2 to 3, many programs no longer ran, and it took the world more than ten years to get over it.</p>
{table(['Version', 'When', 'Big change'], [
    ['Go 1.0', 'March 2012', 'The Go 1 compatibility promise'],
    ['Go 1.11 and 1.13', '2018 and 2019', 'Modules (go.mod) replace GOPATH'],
    ['Go 1.18', 'March 2022', 'Generics (type parameters)'],
    ['Go 1.22', 'February 2024', 'Each loop iteration gets its own variable, range over int, better HTTP routing'],
    ['Go 1.23', 'August 2024', 'Range over functions (iterators)'],
    ['Go 1.26', 'February 2026', 'Green Tea garbage collector on by default, new(expr), errors.AsType'],
    ['Go 1.27', 'August 2026', 'Generic methods, encoding/json/v2, new uuid package']])}
<h3>Two fixed appointments a year</h3>
<p>Every six months there is a new version, one in February and one in August. It is as reliable as the change of the clocks. Go 1.27 came on 19 August 2026. The next one is due in February.</p>
<p>If a security hole is found, it is repaired in the two newest versions and not in older ones. So the rule for you is short: do not stay further behind than one version. Because of the promise this is mostly an afternoon of work, or none at all.</p>
<p>You do not have to know what is in the table by heart. Remember 1.18, since from there on there are generics, and 1.22, since from there on loops behave differently in one small but famous point. If you read an old article on the internet and something does not fit, then look at the date first. Before 2022 or before 2024 explains most of it.</p>
{deep('why the compatibility promise matters', '<p>A bank cannot rewrite a million lines of code every year. Because of the Go 1 promise, teams upgrade Go by changing one line in go.mod and running their tests. The go.mod file also records which Go version the code was written for, and since Go 1.21 the go command can download that toolchain for you automatically (GOTOOLCHAIN).</p>')}
''', kw=['Go 1', 'compatibility promise', 'release cycle', 'Go 1.18 generics', 'Go 1.26', 'Go 1.27', 'GOTOOLCHAIN'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<p>You are standing at the first step, and it is a good one. You know what the language is for, what a program looks like, and what happens when you press the button. The four levels below show the whole way. Nobody goes through it in a month. But from the second level on you can already build things that others use.</p>
{ladder('<p>Go is a language for writing fast programs. You write text files and the go command turns them into a program.</p>',
        '<p>Variables, types, loops, functions, slices, maps, structs and errors. Small command line programs.</p>',
        '<p>Interfaces, generics, goroutines, channels, context, testing, HTTP services and modules.</p>',
        '<p>The scheduler, the garbage collector, escape analysis, the memory model, profiling and large system design.</p>')}
{grow('Write and run small Go programs.', 'Build tested web services and tools.', 'Design and tune large Go systems.')}
<h3>A second example: the ferry on Lake Inari</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On a lake in Finland a small ferry company has three boats and one program that sells tickets. It was written by a student in a language with many packages. Each time a boat gets a new computer somebody has to come from the town, a four hour drive. He installs the language, then eleven packages, then something does not match, then he rings somebody. In winter the road is closed.</p>
<p>The daughter of the owner, Aino, is learning Go. She rewrites the program, in the evenings, over two months. It gets a bit longer than the old one. &ldquo;Where you have three lines I have nine,&rdquo; she tells the student. &ldquo;Then why are you doing it?&rdquo; &ldquo;Because I can still read the nine in spring.&rdquo;</p>
<p>The first evening she curses. The program will not build. She has a variable that is called harbour, and she does not use it. She finds this fussy. Then she sees that she had wanted to print it on the ticket and had forgotten to. In the old program this mistake would have been noticed by a passenger.</p>
<p>In May comes the moment for which she did it. The computer on the smallest boat breaks. It had been an ordinary PC with Linux. The replacement is a tiny board without a fan, with quite a different processor. At the kitchen table Aino types two words more in front of the build command. Four seconds later there is a file. She sends it to the captain. He is 61 and does not like computers. &ldquo;Copy it on there and double click,&rdquo; she says. He does so. It is quiet for a moment. &ldquo;And now?&rdquo; &ldquo;Now it is running.&rdquo; &ldquo;I have not installed anything.&rdquo; &ldquo;There is nothing to install.&rdquo;</p>
<p>Three years later she wants to change something, there is a new price for bicycles. In the meantime there have been six new versions of Go. She takes the newest, builds the old program, and is prepared for a bad evening. It builds. The evening is free. She goes out rowing.</p>
<p>The student, who has since become a friend, asks her whether he should write his next thing in Go too. &ldquo;What is it?&rdquo; &ldquo;A map that shows in colour where the most fish are.&rdquo; She shakes her head. &ldquo;Take what you know. For pictures yours is better.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Go is a language for beginners, because it can do so little.&rdquo; It has little in it on purpose. Kubernetes has several million lines of it. The difficult thing about large programs is seldom that a clever trick is missing. The difficult thing is that a hundred people have to understand each other&rsquo;s code for ten years. A language with few words helps with this just as a small, clear alphabet does. With 26 letters one can write everything.</p>
{task('sum', 'e', 'Your own hello', '<p>Change the program so that it prints exactly the two lines shown below. Use a variable called <code>city</code>.</p>', """
package main

import "fmt"

func main() {
	city := "Pune"
	fmt.Println("Hello from", city)
}
""", """
package main

import "fmt"

func main() {
	city := "Chennai"
	fmt.Println("Hello from", city)
	fmt.Println("Go was born in", 2009)
}
""", 'Hello from Chennai\nGo was born in 2009\n', 'Change the value of city, then add one more Println line.')}
<h3>What the exercise wants from you</h3>
<p>Two small things: change what is in the variable, and add a second line. Type it yourself instead of copying it. Your fingers learn something different from your eyes. Then break it on purpose. Take away a bracket. Write println in small letters. Add a variable that you do not use. Read what Go says each time. After ten minutes you know the most frequent error messages, and later they no longer frighten you.</p>
''', kw=['learning path', 'beginner', 'expert', 'roadmap'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look at the programs that you have used today and guess what is behind the wall. Take one, search for its name together with &ldquo;written in&rdquo;, and see whether you were right.</p>
<p>Then explain the food truck and the restaurant to somebody who has nothing to do with computers. If they can tell you afterwards why the captain did not have to install anything, then you have understood the most important thing about Go.</p>
{recap([
    '<b>Go</b> was designed at Google in 2007 by Griesemer, Pike and Thompson and released on 10 November 2009.',
    '<b>Why</b>: fast builds, one binary, a small language, built in concurrency and a big standard library.',
    '<b>A program</b> is package main with a func main. Unused imports and variables are errors.',
    '<b>go build</b> parses, type checks, compiles and links into one native file. GOOS and GOARCH cross compile.',
    '<b>Releases</b> come every six months. Go 1.27 (August 2026) is current, and the Go 1 promise keeps old code working.'],
    'Foundations 1.2: install Go on your computer and set up VS Code.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which company created Go?', ['Microsoft', 'Google', 'Apple', 'Meta'], 1, 'Search engine.', 'Go was designed at Google in 2007.')
K.quiz('e', 'Which package must a runnable Go program be in?', ['package run', 'package main', 'package app', 'package start'], 1, 'Same name as the starting function.', 'Runnable programs are package main with func main.')
K.quiz('e', 'What does fmt.Println do?', ['Reads a line', 'Prints values with spaces and a new line', 'Formats a disk', 'Opens a file'], 1, 'ln means line.', 'It prints its values separated by spaces and ends the line.')
K.quiz('e', 'Which famous tool is written in Go?', ['Microsoft Word', 'Docker', 'Photoshop', 'Excel'], 1, 'Containers.', 'Docker, Kubernetes and Terraform are written in Go.')
K.quiz('m', 'What happens if you import a package and never use it?', ['A warning only', 'The program does not compile', 'It is ignored', 'It runs slower'], 1, 'Go is strict.', 'Unused imports and unused local variables are compile errors.')
K.quiz('m', 'What does go build produce?', ['A .class file', 'One native executable file', 'A Python script', 'A zip of sources'], 1, 'Single file.', 'It links your code, packages and the runtime into one executable.')
K.quiz('m', 'Which two settings make go build target another computer?', ['GOPATH and GOROOT', 'GOOS and GOARCH', 'GOPROXY and GOSUMDB', 'CGO and GOAMD64'], 1, 'Operating system and architecture.', 'GOOS=windows GOARCH=amd64 go build makes a Windows program.')
K.quiz('m', 'How often does Go release a new major version?', ['Every month', 'Every six months', 'Every five years', 'Never'], 1, 'February and August.', 'Two releases a year.')
K.quiz('h', 'Which release added generics?', ['Go 1.0', 'Go 1.11', 'Go 1.18', 'Go 1.27'], 2, 'March 2022.', 'Type parameters arrived in Go 1.18.')
K.quiz('h', 'What does the Go 1 compatibility promise say?', ['Go never changes', 'Code written for Go 1 keeps compiling with later Go 1 releases', 'Old versions are supported forever', 'Only Google may change Go'], 1, 'Upgrades should not break code.', 'Programs keep building as Go 1.x moves forward.')
K.quiz('h', 'How long is a Go release supported with security fixes?', ['One month', 'Until two newer major releases exist', 'Ten years', 'Forever'], 1, 'Stay on the two newest.', 'Only the two newest major releases get fixes.')
K.quiz('x', 'Interview: why are Go programs easy to deploy in containers?', ['They need the JVM', 'They compile to one static binary with the runtime inside, so the image can be tiny', 'They are interpreted', 'They need Python'], 1, 'What goes inside the image.', 'A Go binary can run in a scratch or distroless image with nothing else installed.')

K.calc('e', 'Go was designed in 2007 and released in 2009. How many years apart?', '2', 'Subtract.', ['2009 minus 2007.', 'The design started two years before release.', eq('2')], check=2)
K.calc('e', 'Go 1.0 came out in 2012 and Go 1.27 in 2026. How many years passed?', '14', 'Subtract.', ['2026 minus 2012.', 'Fourteen years.', eq('14')], check=14)
K.calc('m', 'Two releases come out every year. How many major releases come out in 7 years?', '14', 'Two per year.', ['Two releases a year.', '2 times 7.', eq('14')], check=14)
K.calc('m', 'Go 1.27 came out in August 2026. Only the two newest major releases get fixes. If Go 1.28 comes in February 2027, which is the oldest supported release then? Give the minor number.', '27', 'The two newest are 1.28 and 1.27.', ['Newest: 1.28.', 'Second newest: 1.27.', eq('1.27, so 27')], check=27)
K.calc('h', 'A Go binary is 9 MB. A Python image needs 120 MB of runtime plus 9 MB of code. How many times smaller is the Go image? Give 1 decimal.', '14.3', 'Python total over Go.', ['Python image: 120 + 9 = 129 MB.', '129 / 9 = 14.33.', eq('about 14.3 times smaller')], check=14.3, tol=0.05)
K.calc('h', 'A build takes 3 seconds and a team builds 400 times a day. How many minutes of building is that?', '20', 'Seconds over 60.', ['400 times 3 = 1200 seconds.', '1200 / 60.', eq('20 minutes')], check=20)

K.must('Origin', 'Designed at Google in 2007 by Robert Griesemer, Rob Pike and Ken Thompson, open sourced 10 November 2009, Go 1.0 on 28 March 2012.')
K.must('Program shape', 'package main, imports, func main. Unused imports and unused local variables do not compile.')
K.must('Build', 'go run compiles and runs, go build makes one native executable, GOOS and GOARCH cross compile.')
K.must('Why Go', 'Fast builds, one static binary, small language, goroutines and channels, big standard library, Go 1 promise.')
K.must('Releases', 'Every six months (February and August). Go 1.18 generics, Go 1.26 Green Tea GC, Go 1.27 generic methods and encoding/json/v2.')

T = K.topic(
    slug='go-intro', topic='go-intro', step=(1, 'Meet Go', 'go-f1', 'What Go is, why teams use it, and how to install it on your computer.', 'Beginner'),
    title='What Go is and why it is used', short='What Go is', badge='1.1', minutes=40,
    lead='Where Go came from, why Docker and Kubernetes are written in it, your first program line by line, how go build makes one file, and how Go versions work.',
    desc='Go, Golang, history, Rob Pike, Ken Thompson, Robert Griesemer, why Go, compiled language, static binary, go build, go run, cross compile, GOOS, GOARCH, Docker, Kubernetes, Go 1 compatibility promise, Go 1.27',
    summary='What Go is, why teams use it, your first program and how go build works.',
    keywords=['Go', 'Golang', 'go build', 'static binary', 'Go 1.27'],
    recap='<p>Go is a small, fast, compiled language from Google built for servers, tools and the cloud. A program is package main with func main, and go build turns it into one file you can copy anywhere.</p>',
    added='2026-12-03')
