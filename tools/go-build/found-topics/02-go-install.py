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
{talk('Installing Go gives you one folder with three things inside. The go command, which builds, runs, tests and formats code. The compiler and linker that the go command calls for you. And the full standard library with its source code. There is no separate runtime to install on the computers that run your programs, because the runtime is put inside each program you build. Then you add an editor. Most Go developers use VS Code with the Go extension, or GoLand from JetBrains.')}
{wwh('The Go toolchain: the go command, the compiler, the linker and the standard library, in one folder (GOROOT).',
     'Without it your computer cannot turn .go files into programs. The editor extension adds autocomplete, error marks and a debugger.',
     'Download the installer for your system from go.dev/dl, run it, open a new terminal and type go version.')}
{table(['Piece', 'What it does', 'Where it lives'], [
    ['go command', 'build, run, test, fmt, vet, mod, get, install, doc', 'GOROOT/bin/go'],
    ['Compiler and linker', 'Turn packages into one executable', 'GOROOT/pkg/tool'],
    ['Standard library', 'fmt, net/http, encoding/json and about 150 more packages', 'GOROOT/src'],
    ['GOPATH', 'Downloaded modules and tools you install', '<code>$HOME/go</code> by default'],
    ['gopls', 'The Go language server for editors', 'Installed by the VS Code Go extension']])}
''', kw=['GOROOT', 'GOPATH', 'go command', 'toolchain', 'standard library', 'gopls'])

K.lesson('steps', 'Install Go on Windows, macOS and Linux', f'''
{talk('Pick your operating system in the animation and press Play. On Windows and macOS the installer does almost everything, including adding Go to your PATH. On Linux you unpack a file into /usr/local and add one line to your profile. On every system the last step is the same: open a new terminal and type go version.')}
{viz('goinstall')}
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
{note('The apt package golang-go on older Ubuntu releases can be several versions behind. Use the go.dev tarball, or the snap (sudo snap install go --classic), when you want the current release.', 'warn')}
''', kw=['install Go', 'Windows', 'macOS', 'Linux', 'winget', 'Homebrew', 'tarball', 'PATH', 'go version'])

K.lesson('editor', 'Set up VS Code (or GoLand)', f'''
{talk('An editor that understands Go saves hours. In VS Code, open the Extensions panel and install the extension called Go, published by the Go Team at Google. The first time you open a .go file it offers to install its tools. Say yes. The most important one is gopls, the Go language server. It gives you autocomplete, red underlines for mistakes, rename, go to definition and automatic imports. It also installs dlv, the Delve debugger, so you can set breakpoints and step through code. GoLand from JetBrains has all of this built in.')}
{steps('VS Code setup in five steps', [
    'Install VS Code from code.visualstudio.com.',
    'Extensions panel (Ctrl+Shift+X), search Go, install the one by the Go Team at Google (golang.go).',
    'Open a folder with a .go file. When asked, click Install All to get gopls, dlv and staticcheck.',
    'Turn on format on save: gopls formats with gofmt rules and fixes imports each time you save.',
    'Press F5 on a main package to run it under the Delve debugger with breakpoints.'])}
{table(['Tool', 'What it gives you'], [
    ['gopls', 'Autocomplete, errors as you type, rename, find references, organise imports'],
    ['gofmt (inside gopls)', 'One standard format for all Go code, applied on save'],
    ['dlv (Delve)', 'The debugger: breakpoints, step over, step into, watch variables'],
    ['staticcheck', 'Extra checks for bugs and simpler code']])}
''', kw=['VS Code', 'Go extension', 'gopls', 'Delve', 'dlv', 'GoLand', 'format on save'])

K.lesson('project', 'Your first module, from an empty folder', f'''
{talk('Every Go project today is a module. A module is a folder with a go.mod file that gives the project a name and says which Go version it is written for. You create it with go mod init. The name usually looks like a web address, such as github.com/yourname/hello, because that is where other people will download it from. For a project that will never be shared, any name like example.com/hello works.')}
{sh(['$ mkdir hello && cd hello',
     '$ go mod init example.com/hello',
     'go: creating new go.mod: module example.com/hello',
     '$ code main.go                 # write the program below and save',
     '$ go run .',
     'Hello from my first module!',
     '$ go build                     # makes hello (hello.exe on Windows)',
     '$ ./hello'])}
{gofile('go.mod', """
module example.com/hello

go 1.27
""", {1: 'The module path: the name other code uses to import this module.', 3: 'The Go version this module is written for. Newer language features need a high enough number here.'})}
{gorun('main', """
package main

import "fmt"

func main() {
	fmt.Println("Hello from my first module!")
}
""", {1: 'A runnable program is package main.', 5: 'go run . builds the package in this folder and calls main.'})}
''', kw=['go mod init', 'go.mod', 'module path', 'go run .', 'go build', 'first project'])

K.lesson('env', 'go env, GOPATH and GOTOOLCHAIN', f'''
{talk('The go command has settings called environment variables. You can see all of them with go env. GOROOT is where Go itself is installed. GOPATH, which is your home folder plus go by default, holds the module cache and the programs you install with go install. GOPROXY says where modules are downloaded from, proxy.golang.org by default. And GOTOOLCHAIN, since Go 1.21, lets the go command download a newer Go automatically when a go.mod asks for it.')}
{table(['Variable', 'Default', 'Meaning'], [
    ['GOROOT', 'where Go is installed', 'The toolchain and standard library'],
    ['GOPATH', '<code>$HOME/go</code>', 'Module cache (pkg/mod) and installed tools (bin)'],
    ['GOBIN', '<code>$GOPATH/bin</code>', 'Where go install puts programs'],
    ['GOPROXY', 'https://proxy.golang.org,direct', 'Where modules are downloaded from'],
    ['GOSUMDB', 'sum.golang.org', 'Checks downloaded modules against a public log'],
    ['GOTOOLCHAIN', 'auto', 'Download a newer Go when go.mod needs it'],
    ['GOOS and GOARCH', 'your system', 'The target for go build'],
    ['CGO_ENABLED', '1 on most systems', 'Allow calling C code. Set 0 for a fully static binary']])}
{sh(['$ go env GOPATH GOOS GOARCH',
     '/home/asha/go',
     'linux',
     'amd64',
     '$ go install golang.org/x/tools/cmd/goimports@latest   # lands in $HOME/go/bin',
     '$ go env -w GOPROXY=https://goproxy.io,direct            # change a setting for your user'])}
{deep('GOPATH mode against module mode', '<p>Before Go 1.11 every project had to live inside GOPATH/src. Modules (go.mod) removed that rule, and since Go 1.16 module mode is the default everywhere. You can now keep projects in any folder. GOPATH still exists, but only as the place for the download cache and installed tools.</p>')}
''', kw=['go env', 'GOPATH', 'GOROOT', 'GOPROXY', 'GOSUMDB', 'GOTOOLCHAIN', 'CGO_ENABLED', 'go install'])

K.lesson('trouble', 'When something goes wrong', f'''
{talk('Most setup problems are about PATH. If the terminal says go is not recognised or command not found, the folder with the go program is not on PATH, or the terminal was opened before the install. Close it and open a new one. If go version shows an old version, there are two copies of Go and the old one comes first on PATH. If VS Code shows tools failed to install, run the Go: Install/Update Tools command from the command palette.')}
{table(['What you see', 'Why', 'Fix'], [
    ['go: command not found or not recognized', 'PATH does not include the Go bin folder', 'Open a new terminal, or add the bin folder to PATH'],
    ['go version shows an old version', 'Two installs, the old one first on PATH', 'Remove the old one (which go or where go shows it)'],
    ['go: go.mod file not found', 'You are not inside a module', 'Run go mod init, or cd into the project folder'],
    ['cannot find module providing package', 'An import is not in go.mod', 'Run go mod tidy'],
    ['VS Code: gopls not found', 'Tools not installed', 'Command palette: Go: Install/Update Tools'],
    ['permission denied on Linux', 'Unpacked without sudo or wrong owner', 'Unpack with sudo into /usr/local']])}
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
''', kw=['troubleshooting', 'command not found', 'PATH', 'go mod tidy', 'runtime.Version', 'NumCPU'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Install Go, open a terminal, type go version.</p>',
        '<p>Create modules with go mod init, run and build programs, use VS Code with gopls.</p>',
        '<p>Use go env, GOPROXY, private modules, GOTOOLCHAIN and the Delve debugger.</p>',
        '<p>Pin toolchains in CI, run reproducible builds with -trimpath, cross compile release binaries for many platforms.</p>')}
{grow('Get Go running.', 'Set up a real project.', 'Make builds reproducible for a team.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
