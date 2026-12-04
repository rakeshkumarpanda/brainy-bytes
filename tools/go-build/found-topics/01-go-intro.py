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
{talk('Go is a programming language made at Google. In 2007 three engineers, Robert Griesemer, Rob Pike and Ken Thompson, were tired of waiting for huge C++ programs to compile. They wanted a language that was as fast as C, as easy to read as Python, and built for computers with many cores and programs that talk over networks. Go was shared with the world on 10 November 2009. Today it runs a big part of the cloud: Docker, Kubernetes, Terraform and Prometheus are all written in Go.')}
{wwh('Go (often called Golang because its website was golang.org) is a simple, fast, compiled programming language with built in support for doing many things at the same time.',
     'Big companies needed to build fast, reliable servers quickly, with large teams, and keep them easy to read for years. Older languages were either fast but complex (C++) or simple but slow (Python).',
     'You write plain .go text files. The go command compiles them into one native program. A small runtime inside that program runs goroutines (very light threads) and cleans memory for you with a garbage collector.')}
{scene('a tiffin delivery service', '<p>Think of the dabbawalas of Mumbai. Thousands of lunch boxes move at the same time, each person does one simple job, they pass boxes along clear routes, and almost nothing gets lost. Go was designed for software that works like that: many small workers (goroutines) passing data along clear routes (channels), with simple rules everyone can follow.</p>')}
{note('Go is the name of the language. Golang is only a nickname that helps web searches. Both mean the same thing.', 'tip')}
''', kw=['Go', 'Golang', 'Google', 'Rob Pike', 'Ken Thompson', 'Robert Griesemer', 'compiled language'])

K.lesson('why', 'Why people choose Go', f'''
{talk('Teams pick Go for a few clear reasons. Programs compile in seconds, even big ones. The result is one file that runs without installing anything else, which makes containers tiny. The language is small, so a new team member can read anyone else’s code within weeks. Concurrency is part of the language, so a server can handle thousands of users at once. And the standard library already has a web server, JSON, testing, cryptography and more.')}
{table(['Strength', 'What it means for you', 'Real example'], [
    ['Fast builds', 'Change, build and run in seconds', 'Large services rebuild in seconds instead of minutes'],
    ['One static binary', 'Copy one file to a server or container', 'Docker images of a few megabytes'],
    ['Small language', 'About 25 keywords, one way to format code (gofmt)', 'Code reviews focus on logic, not style'],
    ['Built in concurrency', 'goroutines and channels in the language itself', 'Kubernetes watches thousands of objects at once'],
    ['Big standard library', 'HTTP, JSON, crypto, testing included', 'A web API with no third party packages'],
    ['Stable for years', 'Go 1 compatibility promise since 2012', 'Code from 2012 still builds today']])}
{versus('Go next to languages you may know', ['Question', 'Python', 'Java', 'C++', 'Go'], [
    ['How it runs', 'Interpreted', 'JVM bytecode', 'Native', 'Native'],
    ['Speed', 'Slower', 'Fast', 'Fastest', 'Fast'],
    ['Memory cleanup', 'Garbage collector', 'Garbage collector', 'You manage it', 'Garbage collector'],
    ['Concurrency', 'Threads with a lock (GIL), asyncio', 'Threads, virtual threads', 'Threads', 'Goroutines and channels'],
    ['Deploy', 'Python plus packages', 'A JVM plus jar', 'One binary', 'One binary'],
    ['Learning curve', 'Gentle', 'Medium', 'Steep', 'Gentle']],
    'Go sits between Python and C++: much faster than Python, much simpler than C++.')}
''', kw=['why Go', 'fast compile', 'static binary', 'concurrency', 'standard library', 'Go vs Python', 'Go vs Java'])

K.lesson('first', 'Your first Go program, line by line', f'''
{talk('Every Go program starts the same way. The first line says which package this file belongs to. A program you can run always lives in package main. Then come the imports, the other packages this file uses. Then a function called main. When you run the program, Go calls main, and when main returns, the program ends. Press Step line by line under the program to watch Go run it.')}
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
{note('Go is strict in a helpful way: if you import a package and never use it, or create a variable and never use it, the program does not compile. This keeps code clean.', 'warn')}
''', kw=['hello world', 'package main', 'import', 'func main', 'fmt.Println', 'short variable declaration'])

K.lesson('build', 'How Go turns code into a program', f'''
{talk('Go is a compiled language. Before anything runs, the go command reads your code, checks it, and turns it into machine code for your processor. Then it joins your code, the packages you use and a small runtime into one file. You can even build a Windows program on a Mac by setting two variables, GOOS and GOARCH. This is called cross compiling.')}
{viz('gobuild')}
{sh(['$ go run hello.go          # compile to a temporary file and run it at once',
     'Hello, Asha',
     '$ go build -o hello .      # make a program file called hello',
     '$ ./hello',
     'Hello, Asha',
     '$ GOOS=windows GOARCH=amd64 go build -o hello.exe .   # a Windows program, built anywhere'])}
{steps('What the go command does on go build', [
    'Finds every .go file of the package and every package they import.',
    'Parses the text into a syntax tree and reports syntax errors.',
    'Type checks: types, unused imports and unused variables.',
    'Compiles each package to machine code and caches it.',
    'Links everything with the runtime into one executable file.'])}
''', kw=['go build', 'go run', 'compile', 'link', 'cross compile', 'GOOS', 'GOARCH', 'static binary'])

K.lesson('where', 'Where Go is used', f'''
{talk('You use Go software every day without knowing it. Docker, which packs apps into containers, is written in Go. Kubernetes, which runs those containers across thousands of machines, is written in Go. Terraform builds cloud infrastructure from text files and Prometheus collects metrics from servers. All in Go. Companies such as Google, Uber, Cloudflare, Twitch, PayPal and many Indian startups use Go for APIs, payment systems, chat servers and command line tools.')}
{table(['Area', 'Famous Go projects', 'Why Go fits'], [
    ['Containers and cloud', 'Docker, Kubernetes, containerd, etcd', 'Single binaries, concurrency, fast startup'],
    ['Infrastructure as code', 'Terraform, Pulumi engine, Packer', 'Cross platform command line tools'],
    ['Monitoring', 'Prometheus, Grafana backend, Jaeger', 'Handles many connections at once'],
    ['Web APIs and microservices', 'Payment, ride and chat backends', 'net/http and gRPC, low memory'],
    ['Command line tools', 'GitHub CLI (gh), Hugo, kubectl', 'One file per platform'],
    ['Databases', 'CockroachDB, InfluxDB, Vitess', 'Speed with safe memory']])}
{note('Go is not the best pick for everything. Phone apps, browser front ends, data science notebooks and hard real time systems are usually built with other languages.', 'tip')}
''', kw=['Docker', 'Kubernetes', 'Terraform', 'Prometheus', 'microservices', 'cloud native', 'CLI tools'])

K.lesson('versions', 'Versions and the Go 1 promise', f'''
{talk('Go 1.0 came out on 28 March 2012 with a promise: code written for Go 1 keeps compiling with every later Go 1 release. Since then a new release comes out every six months, in February and August. Go 1.18 in March 2022 added generics. Go 1.26 came in February 2026 and Go 1.27 on 19 August 2026, with generic methods and a new JSON engine. Each release gets security fixes until two newer releases are out, so you should stay on one of the two newest.')}
{table(['Version', 'When', 'Big change'], [
    ['Go 1.0', 'March 2012', 'The Go 1 compatibility promise'],
    ['Go 1.11 and 1.13', '2018 and 2019', 'Modules (go.mod) replace GOPATH'],
    ['Go 1.18', 'March 2022', 'Generics (type parameters)'],
    ['Go 1.22', 'February 2024', 'Each loop iteration gets its own variable, range over int, better HTTP routing'],
    ['Go 1.23', 'August 2024', 'Range over functions (iterators)'],
    ['Go 1.26', 'February 2026', 'Green Tea garbage collector on by default, new(expr), errors.AsType'],
    ['Go 1.27', 'August 2026', 'Generic methods, encoding/json/v2, new uuid package']])}
{deep('why the compatibility promise matters', '<p>A bank cannot rewrite a million lines of code every year. Because of the Go 1 promise, teams upgrade Go by changing one line in go.mod and running their tests. The go.mod file also records which Go version the code was written for, and since Go 1.21 the go command can download that toolchain for you automatically (GOTOOLCHAIN).</p>')}
''', kw=['Go 1', 'compatibility promise', 'release cycle', 'Go 1.18 generics', 'Go 1.26', 'Go 1.27', 'GOTOOLCHAIN'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Here is the whole road. A beginner writes small programs with variables, loops and functions. An intermediate developer uses slices, maps, structs, interfaces and errors well. A professional builds web services and tools with goroutines, tests and profiling. An expert understands the scheduler, the garbage collector and the memory model, and designs systems that run for years.')}
{ladder('<p>Go is a language for writing fast programs. You write text files and the go command turns them into a program.</p>',
        '<p>Variables, types, loops, functions, slices, maps, structs and errors. Small command line programs.</p>',
        '<p>Interfaces, generics, goroutines, channels, context, testing, HTTP services and modules.</p>',
        '<p>The scheduler, the garbage collector, escape analysis, the memory model, profiling and large system design.</p>')}
{grow('Write and run small Go programs.', 'Build tested web services and tools.', 'Design and tune large Go systems.')}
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
''', kw=['learning path', 'beginner', 'expert', 'roadmap'])

K.lesson('recap', 'Chapter summary', f'''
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
