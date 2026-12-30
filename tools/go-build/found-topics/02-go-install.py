# Foundations 1.2: installing Go and setting up an editor. Checked against go.dev/doc/install (Windows MSI, macOS pkg to
# /usr/local/go, Linux tarball: remove /usr/local/go, tar -C /usr/local -xzf, add /usr/local/go/bin to PATH in
# $HOME/.profile), go.dev/dl (go1.27.4 files), go.dev/doc/tutorial/getting-started (go mod init example/hello),
# go.dev/doc/toolchain (GOTOOLCHAIN, Go 1.21+), the VS Code Go extension page (golang.go, installs gopls and dlv),
# go.dev/ref/mod (GOPATH defaults to $HOME/go, go install writes to $GOPATH/bin) and winget id GoLang.Go.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gofile, sh, setup, lab, GO_VERSION

chapter('go-install')
K = Kit()

K.lesson('pieces', 'What you are installing', f'''
<h3>Moving into a new workshop</h3>
<p>Somebody rents a workshop and wants to build furniture. First they need a workbench with tools. Then a store cupboard with screws, hinges and glue, so that they do not have to run to the shop for each screw. And then good light and glasses, so that they can see what they are doing. With the light alone one cannot build a chair, but without it one saws into one&rsquo;s thumb.</p>
<p>It is the same with Go. The tools are the go command. The store cupboard is the standard library. The light is the editor. The first two come together in one package. The third you choose yourself.</p>
{wwh('The Go toolchain: the go command, the compiler, the linker and the standard library, in one folder (GOROOT).',
     'Without it your computer cannot turn .go files into programs. The editor extension adds autocomplete, error marks and a debugger.',
     'Download the installer for your system from go.dev/dl, run it, open a new terminal and type go version.')}
<h3>One command for everything</h3>
<p>In other languages you gather your tools one by one. One program for translating, another for tests, a third for layout, a fourth that fetches packages. For each there are three that compete with each other, and in every company it is a different set.</p>
<p>With Go there is one word, <code>go</code>, and behind it what you want. <code>go build</code> builds. <code>go test</code> tests. <code>go fmt</code> tidies up. If you change jobs and come to another company, then your fingers already know the commands. This is worth more than it sounds.</p>
{table(['Piece', 'What it does', 'Where it lives'], [
    ['go command', 'build, run, test, fmt, vet, mod, get, install, doc', 'GOROOT/bin/go'],
    ['Compiler and linker', 'Turn packages into one executable', 'GOROOT/pkg/tool'],
    ['Standard library', 'fmt, net/http, encoding/json and about 150 more packages', 'GOROOT/src'],
    ['GOPATH', 'Downloaded modules and tools you install', '<code>$HOME/go</code> by default'],
    ['gopls', 'The Go language server for editors', 'Installed by the VS Code Go extension']])}
<h3>What lies where</h3>
<p>Two folders have names that are easily confused. GOROOT is the workshop itself: Go, the compiler, the library. You do not touch anything there. GOPATH is your shed: here lands what is fetched from the internet, and the small helper programs that you install later on. By default it is a folder called <code>go</code> in your home folder.</p>
<p>The library lies there with its complete source code. This is a present that many overlook. If you want to know how professionals write Go, open <code>GOROOT/src/strings</code> and read. It was written by the people who invented the language, and most of it is easier to read than you think.</p>
''', kw=['GOROOT', 'GOPATH', 'go command', 'toolchain', 'standard library', 'gopls'])

K.lesson('steps', 'Install Go on Windows, macOS and Linux', f'''
<h3>Putting the key on the right hook</h3>
<p>Before we install anything, it is worth understanding the one word on which nearly everybody gets stuck: PATH.</p>
<p>Imagine that you call into the house, &ldquo;Bring me the scissors!&rdquo; Somebody goes off to look. They do not search the whole house. They have a list: first the kitchen drawer, then the desk, then the hall. If the scissors are in none of these places, they come back and say, &ldquo;There are none.&rdquo; Although they are lying in the cellar.</p>
<p>If you type <code>go</code> in the terminal, the computer does precisely this. PATH is the list of the folders in which it looks. If the folder with the go program is not on the list, it says &ldquo;command not found&rdquo;, although Go has been installed perfectly well. So the installation consists of two things. Putting the scissors somewhere, and writing the place on the list. On Windows and macOS the installer does both. On Linux you do the second one yourself.</p>
{viz('goinstall')}
<p>Choose your operating system in the animation and go through the steps once before you begin for real. Then take the matching box below.</p>
{setup('Windows 10 or 11', [
    ('Download', f'Open go.dev/dl and download <code>go{GO_VERSION}.windows-amd64.msi</code>. Use the arm64 file on a Windows on ARM laptop.'),
    ('Install', 'Double click the file and accept the defaults. Go is installed under <code>C:\\Program Files\\Go</code> and its bin folder is added to PATH.'),
    ('Or with winget', 'In PowerShell type <code>winget install GoLang.Go</code>.'),
    ('Check', f'Close every terminal, open a new PowerShell and type <code>go version</code>. It prints <code>go version go{GO_VERSION} windows/amd64</code>.')])}
{setup('macOS', [
    ('Download', 'Open go.dev/dl and pick <code>darwin-arm64.pkg</code> for Apple M1 to M4 Macs or <code>darwin-amd64.pkg</code> for Intel Macs.'),
    ('Install', 'Double click the .pkg. Go goes to <code>/usr/local/go</code> and <code>/usr/local/go/bin</code> is put on PATH.'),
    ('Or with Homebrew', 'Type <code>brew install go</code> in Terminal.'),
    ('Check', 'Open a new Terminal window and type <code>go version</code>.')])}
{setup('Linux (Ubuntu, Debian, Fedora, Arch and others)', [
    ('Download', f'<code>curl -LO https://go.dev/dl/go{GO_VERSION}.linux-amd64.tar.gz</code> (use linux-arm64 on a Raspberry Pi 4 or 5).'),
    ('Remove an old Go first', '<code>sudo rm -rf /usr/local/go</code>. Unpacking over an old copy breaks the install.'),
    ('Unpack', f'<code>sudo tar -C /usr/local -xzf go{GO_VERSION}.linux-amd64.tar.gz</code>'),
    ('Add to PATH', 'Add <code>export PATH=$PATH:/usr/local/go/bin:$HOME/go/bin</code> to <code>~/.profile</code>, then run <code>source ~/.profile</code>.'),
    ('Check', '<code>go version</code>')])}
<h3>Why everybody says &ldquo;open a new terminal&rdquo;</h3>
<p>A terminal reads the list once, when it is opened. After that it no longer looks. If you change the list while it is open, it does not notice. This is why it does not work after installing, one tries it five times, is annoyed, restarts the computer, and suddenly it works. The restart was not needed. A new window would have been enough.</p>
<h3>Why the old copy has to go first on Linux</h3>
<p>In the third box it says that <code>/usr/local/go</code> should be removed first. If you unpack a new version over an old one, then the files with the same name are replaced. But files that existed only in the old version stay. Now you have a mixture of two versions, and it produces errors that nobody in the world can explain to you. It is as if one put a new jigsaw into the box with the old one.</p>
<p>Look closely at the command with <code>rm -rf</code> before you press Enter. It deletes without asking. The path must be exactly as it stands there.</p>
{note('The apt package golang-go on older Ubuntu releases can be several versions behind. Use the go.dev tarball, or the snap (sudo snap install go --classic), when you want the current release.', 'warn')}
''', kw=['install Go', 'Windows', 'macOS', 'Linux', 'winget', 'Homebrew', 'tarball', 'PATH', 'go version'])

K.lesson('editor', 'Set up VS Code (or GoLand)', f'''
<h3>The passenger who knows the way</h3>
<p>You can drive through a strange town with a map on your knees. It works. But it is nicer with somebody next to you who says in good time, &ldquo;In 200 metres on the left. Careful, one way street.&rdquo; You are still driving. You only look at the road instead of at the map.</p>
<p>A good editor is this passenger. You could write Go in the simplest text program there is. But then you only notice that something is wrong when you build.</p>
{steps('VS Code setup in five steps', [
    'Install VS Code from code.visualstudio.com.',
    'Extensions panel (Ctrl+Shift+X), search Go, install the one by the Go Team at Google (golang.go).',
    'Open a folder with a .go file. When asked, click Install All to get gopls, dlv and staticcheck.',
    'Turn on format on save: gopls formats with gofmt rules and fixes imports each time you save.',
    'Press F5 on a main package to run it under the Delve debugger with breakpoints.'])}
<h3>What happens when you save</h3>
<p>The fourth step is the one that surprises people the most. You write something, crooked, with spaces everywhere, and press save. Hop, it is tidy. Everything jumps into the right place. If you have used <code>strings.ToUpper</code> and forgotten the import at the top, then it is suddenly there too.</p>
<p>This is gofmt, together with gopls. After two days you no longer think about it and simply type away untidily. Let it do this work. It never gets tired of it.</p>
{table(['Tool', 'What it gives you'], [
    ['gopls', 'Autocomplete, errors as you type, rename, find references, organise imports'],
    ['gofmt (inside gopls)', 'One standard format for all Go code, applied on save'],
    ['dlv (Delve)', 'The debugger: breakpoints, step over, step into, watch variables'],
    ['staticcheck', 'Extra checks for bugs and simpler code']])}
<h3>The helper behind the scenes</h3>
<p>gopls is a separate program that runs in the background. It constantly reads along in your project and answers the editor&rsquo;s questions. What type is this? Where is this function defined? Who uses it? Because this is a program of its own, it works in just the same way in VS Code, in Vim, in Emacs and in others.</p>
<p>Three keys are enough for the beginning. Hold the mouse over a name and you see what it is. F12 jumps to where it was written. F2 renames it, everywhere in the whole project, without breaking anything. The last one makes you brave. You no longer have to find the perfect name straight away.</p>
<p>And get to know the debugger early on, F5. You can stop the program in the middle and look into the variables. Many people print things with Println for years because they were too shy to press F5 for once.</p>
''', kw=['VS Code', 'Go extension', 'gopls', 'Delve', 'dlv', 'GoLand', 'format on save'])

K.lesson('project', 'Your first module, from an empty folder', f'''
<h3>Writing the name on the exercise book</h3>
<p>At the beginning of the school year each child gets a new exercise book, and before anything is written in it, the name goes on the cover. Otherwise after a week nobody knows whose it is.</p>
<p>A project in Go is called a module, and the name on the cover is in a file called go.mod. You create it once, with <code>go mod init</code>, and after that you hardly ever touch it by hand.</p>
{sh(['$ mkdir hello && cd hello',
     '$ go mod init example.com/hello',
     'go: creating new go.mod: module example.com/hello',
     '$ code main.go                 # write the program below and save',
     '$ go run .',
     'Hello from my first module!',
     '$ go build                     # makes hello (hello.exe on Windows)',
     '$ ./hello'])}
<h3>Why the name looks like a web address</h3>
<p><code>example.com/hello</code> looks strange for a folder on your own computer. The reason is the future. If one day you give your code away to others, they have to be able to find it. So one takes the address under which it will lie, <code>github.com/asha/hello</code> for instance. This way there can never be two modules in the world with the same name, just as no two houses have the same address.</p>
<p>If you never want to share it, then it does not matter. Take example.com. This domain is reserved for examples and belongs to nobody.</p>
{gofile('go.mod', """
module example.com/hello

go 1.27
""", {1: 'The module path: the name other code uses to import this module.', 3: 'The Go version this module is written for. Newer language features need a high enough number here.'})}
<h3>Two lines and what they do</h3>
<p>The first is the name. The second says for which version of Go this was written. It is more than a note. If it says 1.17 there, Go refuses to accept generics, since they did not exist then. And because loops have behaved differently since 1.22, this number decides which behaviour your program gets. This is how the promise from the last chapter is kept: old code with an old number behaves as before.</p>
{gorun('main', """
package main

import "fmt"

func main() {
	fmt.Println("Hello from my first module!")
}
""", {1: 'A runnable program is package main.', 5: 'go run . builds the package in this folder and calls main.'})}
<h3>The dot in go run .</h3>
<p>In the terminal it says <code>go run .</code> with a dot. The dot means &ldquo;this folder here&rdquo;. Go takes all the Go files that lie in it, and not just one. As long as you have only one file, <code>go run main.go</code> does the same. As soon as you have a second one, it no longer does, and it complains about functions that do not exist, although they are in the file next to it. So get used to the dot from the beginning.</p>
''', kw=['go mod init', 'go.mod', 'module path', 'go run .', 'go build', 'first project'])

K.lesson('env', 'go env, GOPATH and GOTOOLCHAIN', f'''
<h3>The settings in the car</h3>
<p>A car has seats, mirrors and a steering wheel that can be adjusted. The person who buys it drives for months without touching them. One day somebody taller gets in, and then it is good to know where the lever is.</p>
<p>The go command has such settings too. <code>go env</code> shows all of them. There are about forty, and you will change two or three of them in your life.</p>
{table(['Variable', 'Default', 'Meaning'], [
    ['GOROOT', 'where Go is installed', 'The toolchain and standard library'],
    ['GOPATH', '<code>$HOME/go</code>', 'Module cache (pkg/mod) and installed tools (bin)'],
    ['GOBIN', '<code>$GOPATH/bin</code>', 'Where go install puts programs'],
    ['GOPROXY', 'https://proxy.golang.org,direct', 'Where modules are downloaded from'],
    ['GOSUMDB', 'sum.golang.org', 'Checks downloaded modules against a public log'],
    ['GOTOOLCHAIN', 'auto', 'Download a newer Go when go.mod needs it'],
    ['GOOS and GOARCH', 'your system', 'The target for go build'],
    ['CGO_ENABLED', '1 on most systems', 'Allow calling C code. Set 0 for a fully static binary']])}
<h3>The three that you will really meet</h3>
<p>GOPATH: if you install a tool with <code>go install</code> and the computer then says that it does not know it, then the folder <code>go/bin</code> in your home folder is not on the list. You remember the scissors.</p>
<p>GOPROXY: when you fetch a package, it does not come directly from the author but from a large store that Google runs. This has a good reason. If the author deletes their package one day, it is still in the store. In some companies nothing may be fetched from outside, and then the address of their own store goes in here.</p>
<p>GOTOOLCHAIN: this is the friendliest of all. You open somebody else&rsquo;s project, their go.mod asks for Go 1.27, and you have 1.26. In the past an afternoon was gone. Today Go fetches the right version by itself, uses it for this project, and leaves yours as it is.</p>
{sh(['$ go env GOPATH GOOS GOARCH',
     '/home/asha/go',
     'linux',
     'amd64',
     '$ go install golang.org/x/tools/cmd/goimports@latest   # lands in $HOME/go/bin',
     '$ go env -w GOPROXY=https://goproxy.io,direct            # change a setting for your user'])}
<h3>A program that checks the packages</h3>
<p>GOSUMDB is in the table as well, and you never notice it, which is a compliment. For each package version there is a fingerprint in a public list. If Go fetches something, it calculates the fingerprint and compares. If somebody had secretly changed something in the package, then it would no longer fit, and Go stops. It is like the seal on a jar of jam. You only look at it if it is broken.</p>
{deep('GOPATH mode against module mode', '<p>Before Go 1.11 every project had to live inside GOPATH/src. Modules (go.mod) removed that rule, and since Go 1.16 module mode is the default everywhere. You can now keep projects in any folder. GOPATH still exists, but only as the place for the download cache and installed tools.</p>')}
''', kw=['go env', 'GOPATH', 'GOROOT', 'GOPROXY', 'GOSUMDB', 'GOTOOLCHAIN', 'CGO_ENABLED', 'go install'])

K.lesson('trouble', 'When something goes wrong', f'''
<h3>The doctor asks three questions</h3>
<p>A good doctor does not begin with an operation. Where does it hurt? Since when? What did you change? In nine out of ten cases it is something simple.</p>
<p>If Go does not work, ask in this order. Is it on the list, that is, does <code>go version</code> say anything at all? Is it the right one, that is, does the number fit? Am I in the right folder, that is, is there a go.mod here?</p>
{table(['What you see', 'Why', 'Fix'], [
    ['go: command not found or not recognized', 'PATH does not include the Go bin folder', 'Open a new terminal, or add the bin folder to PATH'],
    ['go version shows an old version', 'Two installs, the old one first on PATH', 'Remove the old one (which go or where go shows it)'],
    ['go: go.mod file not found', 'You are not inside a module', 'Run go mod init, or cd into the project folder'],
    ['cannot find module providing package', 'An import is not in go.mod', 'Run go mod tidy'],
    ['VS Code: gopls not found', 'Tools not installed', 'Command palette: Go: Install/Update Tools'],
    ['permission denied on Linux', 'Unpacked without sudo or wrong owner', 'Unpack with sudo into /usr/local']])}
<h3>Reading the first two lines</h3>
<p>&ldquo;command not found&rdquo;: the scissors are not on the list. New window first. If this does not help, look at whether the bin folder is really in PATH.</p>
<p>An old version, although you have just installed the new one: there are two pairs of scissors in the house, and the one in the kitchen drawer is found first. <code>which go</code> on Mac and Linux, or <code>where go</code> on Windows, shows you which one is being taken. On Linux this often comes from the package manager of the system, which had brought an old Go of its own.</p>
<p>The third is the one that you will see most often, &ldquo;go.mod file not found&rdquo;. You are standing in the wrong folder. This happens to people with 20 years of experience too, on Mondays especially.</p>
{lab('check your setup', '<ol><li>Run <code>go version</code> and <code>go env GOPATH</code>.</li><li>Create a module with <code>go mod init example.com/check</code>.</li><li>Write the program below, run it with <code>go run .</code>, then build it with <code>go build</code> and run the file it made.</li><li>Open the folder in VS Code, hover over <code>Println</code> and see its documentation.</li></ol>')}
{gorun('check', """
package main

import (
	"fmt"
	"runtime"
)

func main() {
	fmt.Println("Go is working")
	fmt.Println("Go version starts with go1:", runtime.Version()[:3] == "go1")
	fmt.Println("CPU cores Go can use:", runtime.NumCPU() > 0)
}
""", {5: 'The runtime package tells you about the Go runtime inside your program.', 10: 'runtime.Version() returns a text such as go1.27.4. We only check that it starts with go1.', 11: 'NumCPU counts the logical processors. We print true so the output is the same on every computer.'})}
<h3>Why the program prints true and not the number</h3>
<p>In a book one would print the version and the number of cores. Here it only checks whether the version begins with &ldquo;go1&rdquo; and whether there is at least one core. This way the output is the same on every computer, and you can compare yours with the one here line by line. Change it and print the real values for yourself. If you have eight cores, then you will see in the third section what one can do with all eight at the same time.</p>
''', kw=['troubleshooting', 'command not found', 'PATH', 'go mod tidy', 'runtime.Version', 'NumCPU'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<p>You now have a workshop with light. Do not underrate this. A surprisingly large number of people give up on programming before they have written the first line, because of the installation and not because of the programming.</p>
{ladder('<p>Install Go, open a terminal, type go version.</p>',
        '<p>Create modules with go mod init, run and build programs, use VS Code with gopls.</p>',
        '<p>Use go env, GOPROXY, private modules, GOTOOLCHAIN and the Delve debugger.</p>',
        '<p>Pin toolchains in CI, run reproducible builds with -trimpath, cross compile release binaries for many platforms.</p>')}
{grow('Get Go running.', 'Set up a real project.', 'Make builds reproducible for a team.')}
<h3>A second example: the computer room of Mr Bello</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Bello teaches at a school in Kaduna. The computer room has 18 machines, some with Windows, three old ones with Linux, and he has brought along his own Mac. On Thursday 18 children are to write their first Go program. It is Tuesday.</p>
<p>He starts with one of the Windows machines. Double click, next, next, finished. He types <code>go version</code> in the window that has been open the whole time. &ldquo;Not recognised.&rdquo; He installs it once more. The same. His niece Hauwa, 12, is sitting next to him eating groundnuts. &ldquo;At home I always close it and open it again,&rdquo; she says. &ldquo;With what?&rdquo; &ldquo;With everything.&rdquo; He closes the window and opens a new one. There it is.</p>
<p>He writes on the board in large letters: NEW WINDOW.</p>
<p>With the Linux machines it takes longer. On one of them the version is from years ago, although he has just unpacked the new one. He types <code>which go</code>, and it shows a folder that he did not know. Somebody had installed a Go there once, long before his time. Two pairs of scissors. He takes the old one away. On the next machine he looks for this first.</p>
<p>On the third there are errors that make no sense at all. The compiler complains about its own library. He is about to write the machine off. Then Hauwa reads the instructions aloud, slowly, with her finger. &ldquo;Remove the old one first. Did you do that?&rdquo; He had unpacked it over the old one. He deletes the folder, looks at the path three times before he presses Enter, and unpacks it again. It works.</p>
<p>The internet in the school is slow. If on Thursday 18 machines fetch packages at once, nothing will move. For the first lesson they need nothing except the standard library, and it is already on every machine. He is grateful to somebody in California whom he will never meet.</p>
<p>On Wednesday evening he writes a sheet for the children. It has only four lines. Make a folder. Write the name on it, <code>go mod init</code>. Write the program. <code>go run .</code> with the dot. He underlines the dot twice.</p>
<p>On Thursday 17 of the 18 greet the world within a quarter of an hour. With the eighteenth it says, &ldquo;go.mod file not found.&rdquo; The boy, Sani, has got into another folder. Mr Bello wants to help him. Hauwa is quicker. She is not even in this class. &ldquo;Where are you standing?&rdquo; she asks. Sani looks at his feet. &ldquo;On the computer,&rdquo; she says.</p>
<p>At the end of the lesson one girl asks if she can take the program home. Her brother has a Windows laptop without anything on it. Mr Bello shows her how to build it, and she puts the file on a stick. &ldquo;And what does he have to install?&rdquo; &ldquo;Nothing.&rdquo; She does not believe him and writes his telephone number down on her hand, just in case. She does not ring.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I have to have the perfect setup first.&rdquo; There are people who compare editors for three weeks, choose colours, install forty extensions, and have not written one loop. Take VS Code and the one extension. It is good enough for the next two years. If something annoys you every day, then change this one thing. One does not learn to cook by buying pans.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Open a terminal and type <code>go env GOROOT GOPATH</code>. Go to the first of the two folders, look into <code>src/fmt</code>, and open a file. You will not understand everything. But look for a function that begins with &ldquo;Println&rdquo; and count its lines. You will be surprised how short it is.</p>
<p>Then explain to somebody the story with the scissors and the list. It is not only true of Go. It explains half of all the problems that people have with a terminal.</p>
{recap([
    '<b>Install</b>: MSI on Windows, .pkg on macOS, tarball into /usr/local on Linux. Then open a new terminal and run go version.',
    '<b>Editor</b>: VS Code with the Go extension installs gopls (language server) and dlv (debugger).',
    '<b>Module</b>: go mod init example.com/hello creates go.mod. go run . runs it, go build makes a file.',
    '<b>Settings</b>: go env shows GOROOT, GOPATH, GOPROXY, GOTOOLCHAIN and more.',
    '<b>Most problems</b> are PATH problems. Open a new terminal first.'],
    'Foundations 2.1: variables, types, constants and zero values.')}
''', kw=['summary'])

K.quiz('e', 'Which command checks that Go is installed?', ['go check', 'go version', 'go install', 'go hello'], 1, 'It prints a version.', 'go version prints something like go1.27.4 with your OS.')
K.quiz('e', 'Where does the Linux tarball get unpacked?', ['/etc', '/usr/local', '/tmp', '/home'], 1, 'It creates /usr/local/go.', 'tar -C /usr/local -xzf makes /usr/local/go.')
K.quiz('e', 'What file makes a folder a Go module?', ['main.go', 'go.mod', 'package.json', 'Makefile'], 1, 'Created by go mod init.', 'go.mod names the module and its Go version.')
K.quiz('e', 'Which tool gives VS Code autocomplete for Go?', ['gofmt', 'gopls', 'go vet', 'gcc'], 1, 'Language server.', 'gopls is the Go language server.')
K.quiz('m', 'The terminal says go is not recognized right after installing. What do you try first?', ['Reinstall Windows', 'Open a new terminal so it reads the new PATH', 'Delete GOPATH', 'Buy a new computer'], 1, 'PATH is read when a terminal starts.', 'A terminal opened before the install has the old PATH.')
K.quiz('m', 'What is the default GOPATH?', ['/usr/local/go', 'the go folder in your home directory', 'C:/Go', 'the project folder'], 1, 'Your home folder.', 'GOPATH defaults to $HOME/go.')
K.quiz('m', 'Where does go install put programs by default?', ['/usr/bin', 'GOPATH/bin', 'the current folder', 'GOROOT/src'], 1, 'GOBIN.', 'Into $GOPATH/bin unless GOBIN is set.')
K.quiz('m', 'What does GOPROXY control?', ['The CPU', 'Where modules are downloaded from', 'The editor theme', 'Garbage collection'], 1, 'Downloads.', 'By default proxy.golang.org, then direct.')
K.quiz('h', 'Why must you remove /usr/local/go before unpacking a new Linux tarball?', ['To save space', 'Unpacking over an old copy mixes files from two versions and breaks the install', 'Linux needs a reboot', 'It is faster'], 1, 'Old files stay.', 'go.dev/doc/install says to remove the previous install first.')
K.quiz('h', 'What does GOTOOLCHAIN=auto do?', ['Turns off Go', 'Lets the go command download and use a newer Go when go.mod requires it', 'Updates VS Code', 'Deletes old modules'], 1, 'Since Go 1.21.', 'It switches toolchains based on the go and toolchain lines.')
K.quiz('x', 'Interview: why set CGO_ENABLED=0 when building for a scratch container?', ['It makes code slower', 'It forbids calling C, so the binary does not depend on the C library and runs in an empty image', 'It is required for Windows', 'It turns on generics'], 1, 'Static linking.', 'Without cgo, the binary needs no libc.')

K.calc('e', 'The Go tarball is about 75 MB. Your connection downloads 5 MB per second. How many seconds?', '15', 'Size over speed.', ['75 MB.', '5 MB per second.', eq('75 / 5 = 15 seconds')], check=15)
K.calc('e', 'You build for 3 operating systems and 2 processors each. How many program files?', '6', 'Multiply.', ['3 GOOS values.', '2 GOARCH values each.', eq('3 &times; 2 = 6')], check=6)
K.calc('m', 'A team of 12 each saves 10 minutes a week thanks to gopls autocomplete. How many hours a week in total?', '2', 'Minutes over 60.', ['12 &times; 10 = 120 minutes.', '120 / 60.', eq('2 hours')], check=2)
K.calc('m', 'Go 1.27.4 is the fourth patch after 1.27.0. If patches come about once a month starting in September 2026, in which month did 1.27.4 come? Give the month number.', '12', 'Count months.', ['1.27.1 in September (9).', '1.27.4 is three more months later.', eq('9 + 3 = 12, December')], check=12)
K.calc('h', 'The module cache holds 40 modules of 3.5 MB on average. How many MB is that?', '140', 'Multiply.', ['40 modules.', '3.5 MB each.', eq('40 &times; 3.5 = 140 MB')], check=140)
K.calc('h', 'A clean build takes 24 seconds. With the build cache only 2 of 12 packages are rebuilt. If each package costs the same, how many seconds does the cached build take?', '4', 'Fraction of the work.', ['24 / 12 = 2 seconds per package.', '2 packages rebuilt.', eq('2 &times; 2 = 4 seconds')], check=4)

K.must('Install', 'Windows MSI or winget GoLang.Go, macOS .pkg or brew install go, Linux tarball into /usr/local plus PATH. Check with go version in a new terminal.')
K.must('Editor', 'VS Code Go extension installs gopls (autocomplete, errors, rename) and dlv (Delve debugger). GoLand is the paid alternative.')
K.must('Module', 'go mod init example.com/hello creates go.mod with the module path and go version. go run . and go build use it.')
K.must('Environment', 'GOROOT is Go itself, GOPATH defaults to $HOME/go (cache and installed tools), GOPROXY, GOSUMDB, GOTOOLCHAIN, CGO_ENABLED.')
K.must('Troubleshooting', 'command not found means PATH. Old version means two installs. go.mod not found means run go mod init or cd into the project.')

T = K.topic(
    slug='go-install', topic='go-install', step=(1, 'Meet Go', 'go-f1', 'What Go is, why teams use it, and how to install it on your computer.', 'Beginner'),
    title='Install Go and set up your editor', short='Install and setup', badge='1.2', minutes=45,
    lead='Install Go on Windows, macOS or Linux step by step, set up VS Code with gopls and the Delve debugger, create your first module and fix the common setup problems.',
    desc='install Go, Windows, macOS, Linux, winget, Homebrew, tarball, PATH, VS Code, Go extension, gopls, Delve, GoLand, go mod init, go.mod, go env, GOPATH, GOROOT, GOPROXY, GOTOOLCHAIN, troubleshooting',
    summary='Install Go on any computer, set up VS Code and create your first module.',
    keywords=['install Go', 'VS Code', 'gopls', 'go mod init', 'go env'],
    recap='<p>Install the toolchain from go.dev/dl, add an editor with gopls, and start every project with go mod init.</p>',
    added='2026-12-03')
