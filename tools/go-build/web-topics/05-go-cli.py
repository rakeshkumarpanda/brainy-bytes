# Building real systems 3.1: command line tools. Checked against the flag package docs (Int, Bool, String, Duration,
# Var, Parse stops at the first non flag argument or after --, one or two dashes, -flag=value, bool flags take no
# value, Args and NArg, NewFlagSet with ContinueOnError and ExitOnError, exit status 2 on a parse error), os (Args,
# Exit, Stdin, Stdout, Stderr), os/signal NotifyContext, the embed package (//go:embed with string, []byte and
# embed.FS), and the project pages of Cobra, urfave/cli and GoReleaser. Programs run with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-cli')
K = Kit()

K.lesson('why', 'Why Go is great for command line tools', f'''
{talk('Many tools developers type every day are written in Go: docker, kubectl, terraform, hugo, gh from GitHub and the go command itself. The reason is simple. go build gives one file with no runtime to install, it starts in milliseconds, and you can build it for Windows, macOS and Linux from one laptop. A user downloads one file and runs it, like installing a single app on a phone. The flag package in the standard library reads options such as minus port 9000.')}
{viz('goflags')}
{gorun('flags', """
package main

import (
	"flag"
	"fmt"
	"time"
)

func main() {
	fs := flag.NewFlagSet("serve", flag.ContinueOnError)
	port := fs.Int("port", 8080, "port to listen on")
	verbose := fs.Bool("v", false, "print more details")
	name := fs.String("name", "site", "site name")
	wait := fs.Duration("timeout", 5*time.Second, "shutdown timeout")

	err := fs.Parse([]string{"-port", "9000", "-v", "--timeout=30s", "start", "./public"})
	fmt.Println("error:", err)
	fmt.Println(*port, *verbose, *name, *wait)
	fmt.Println("rest:", fs.Args(), fs.NArg())
}
""", {10: 'A flag set. Real programs often use the global flag functions and flag.Parse().',
      11: 'Each call returns a pointer, filled in by Parse.',
      12: 'A bool flag needs no value.',
      14: 'Durations understand 30s, 2m, 1h.',
      16: 'In a real program this slice is os.Args[1:].',
      18: 'Defaults stay unless a flag changed them.',
      19: 'Words after the flags are left for you.'}, title='Reading flags with the flag package')}
''', kw=['command line', 'CLI', 'flag package', 'flag.Int', 'flag.Parse', 'os.Args'])

K.lesson('sub', 'Subcommands and exit codes', f'''
{talk('Bigger tools have subcommands, like git commit and git push, each with its own flags. With the standard library you read the first word and give each subcommand its own FlagSet. Programs also talk back with an exit code: 0 means success and any other number means failure, so scripts and CI can react. Errors go to standard error, and real output goes to standard output, so piping works cleanly. For very large tools, the Cobra library, used by kubectl and Hugo, adds help pages and shell completion.')}
{gorun('todo', """
package main

import (
	"flag"
	"fmt"
	"os"
	"strings"
)

var tasks []string

func run(args []string) int {
	if len(args) == 0 {
		fmt.Fprintln(os.Stdout, "usage: todo add|list")
		return 2
	}
	switch args[0] {
	case "add":
		fs := flag.NewFlagSet("add", flag.ContinueOnError)
		urgent := fs.Bool("urgent", false, "mark as urgent")
		if err := fs.Parse(args[1:]); err != nil {
			return 2
		}
		text := strings.Join(fs.Args(), " ")
		if *urgent {
			text = "[!] " + text
		}
		tasks = append(tasks, text)
		return 0
	case "list":
		for i, t := range tasks {
			fmt.Printf("%d. %s\\n", i+1, t)
		}
		return 0
	}
	fmt.Fprintf(os.Stdout, "unknown command %q\\n", args[0])
	return 1
}

func main() {
	fmt.Println(run([]string{"add", "buy", "milk"}))
	fmt.Println(run([]string{"add", "-urgent", "pay", "rent"}))
	fmt.Println(run([]string{"list"}))
	fmt.Println(run([]string{"remove"}))
}
""", {12: 'run returns an exit code. main would call os.Exit(run(os.Args[1:])).',
      14: 'Messages for people usually go to os.Stderr. Stdout here keeps the demo output in one place.',
      17: 'The first word picks the subcommand.',
      19: 'Each subcommand has its own flags.',
      24: 'What is left after the flags is the task text.',
      36: 'Unknown command: a non zero code tells scripts it failed.'}, title='A tiny todo tool with subcommands')}
{table(['Exit code', 'Usual meaning'], [
    ['0', 'Success'],
    ['1', 'General failure'],
    ['2', 'Wrong usage (the flag package uses it for bad flags)'],
    ['130', 'Stopped with Ctrl+C on Unix shells (128 + signal 2)']])}
{note('Keep os.Exit in main only. It skips deferred functions, so a run function that returns a code is easier to test and cleans up properly.', 'warn')}
''', kw=['subcommands', 'FlagSet', 'exit codes', 'os.Exit', 'stderr', 'Cobra'])

K.lesson('pipe', 'Pipes, signals and embedded files', f'''
{talk('Good command line tools work well with others. They read from standard input when no file is given, so you can pipe data in, and they stop cleanly when the user presses Ctrl C. signal dot NotifyContext gives a context that is cancelled on that signal, exactly like a deadline. The embed package can also put files such as templates, default configs or a whole web folder inside the binary at build time, so the user still gets only one file.')}
{gorun('wc', """
package main

import (
	"bufio"
	"fmt"
	"os"
	"strings"
)

func main() {
	sc := bufio.NewScanner(os.Stdin)
	lines, words, chars := 0, 0, 0
	for sc.Scan() {
		line := sc.Text()
		lines++
		words += len(strings.Fields(line))
		chars += len(line) + 1
	}
	fmt.Printf("%d %d %d\\n", lines, words, chars)
}
""", {11: 'Read whatever is piped in.',
      15: 'Count lines, words and bytes like the Unix wc tool.'}, stdin='go is simple\nand fast to build\n', title='A tiny wc: try your own text as input')}
{sh(['$ printf "go is simple\\nand fast to build\\n" | ./wc', '2 7 31'], 'Using it in a pipe')}
{gomodule('embed', {'go.mod': """
module example.com/greet

go 1.27
""", 'banner.txt': 'Welcome to Brainy Bytes CLI v1.0\n', 'main.go': """
package main

import (
	_ "embed"
	"fmt"
	"strings"
)

//go:embed banner.txt
var banner string

func main() {
	fmt.Println(strings.TrimSpace(banner))
	fmt.Println("length:", len(banner))
}
"""}, notes={'main.go': {9: 'The file is read at build time and stored in the variable.'}}, title='go:embed puts a file inside the binary (real run)')}
{gofile('signal.go', """
ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
defer stop()
if err := process(ctx, files); errors.Is(err, context.Canceled) {
	fmt.Fprintln(os.Stderr, "stopped by user")
	os.Exit(130)
}
""", {1: 'ctx is cancelled when the user presses Ctrl+C.',
      3: 'Long work checks ctx.Done() and returns early.'}, title='Stopping cleanly on Ctrl+C')}
''', kw=['stdin', 'pipes', 'signal.NotifyContext', 'Ctrl+C', 'go:embed', 'embed.FS'])

K.lesson('ship', 'Building and shipping your tool', f'''
{talk('Shipping is where Go shines. Set GOOS and GOARCH to build for any system. Add minus ldflags with minus s and minus w to drop debug tables and shrink the file, and minus X to stamp a version string in. Since Go 1.18 the binary also records its module versions and Git commit, which go version minus m can print. GoReleaser automates all of this: it builds every target, makes archives and checksums, and publishes a GitHub release and Homebrew formula from one config file.')}
{gomodule('version', {'go.mod': """
module example.com/hello

go 1.27
""", 'main.go': """
package main

import "fmt"

var version = "dev"

func main() {
	fmt.Println("hello version", version)
}
"""}, cmd=(('go', 'run', '.'), ('go', 'run', '-ldflags=-X main.version=1.4.2', '.')), notes={'main.go': {5: 'A plain variable that the linker can overwrite with -X.'}}, title='Stamping a version at build time (real run)')}
{sh(['$ GOOS=windows GOARCH=amd64 go build -o hello.exe .',
     '$ GOOS=darwin  GOARCH=arm64 go build -o hello-mac .',
     '$ GOOS=linux   GOARCH=arm64 go build -ldflags="-s -w" -o hello-pi .',
     '$ go version -m ./hello-pi        # shows the module path and versions inside',
     '$ goreleaser release --clean       # build, archive, checksum and publish'], 'Cross compiling and releasing')}
''', kw=['cross compile', 'GOOS', 'GOARCH', 'ldflags', 'version stamping', 'GoReleaser'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Read os.Args and simple flags, print results.</p>',
        '<p>Subcommands with FlagSet, exit codes, stdin and stdout, errors on stderr.</p>',
        '<p>Signals with NotifyContext, go:embed, version stamping, cross compiling.</p>',
        '<p>Cobra or urfave/cli with completion, config files and env vars, GoReleaser pipelines, signed releases.</p>')}
{grow('Parse flags.', 'Build a real tool.', 'Ship it everywhere.')}
{task('greet', 'e', 'Add a flag', '<p>Add a string flag <code>-name</code> with default <code>world</code> and a bool flag <code>-shout</code>. Parsing <code>-name Asha -shout</code> must print <code>HELLO, ASHA!</code>.</p>', """
package main

import (
	"flag"
	"fmt"
	"strings"
)

func main() {
	fs := flag.NewFlagSet("greet", flag.ContinueOnError)
	fs.Parse([]string{"-name", "Asha", "-shout"})
	msg := "hello, world!"
	_ = strings.ToUpper
	fmt.Println(msg)
}
""", """
package main

import (
	"flag"
	"fmt"
	"strings"
)

func main() {
	fs := flag.NewFlagSet("greet", flag.ContinueOnError)
	name := fs.String("name", "world", "who to greet")
	shout := fs.Bool("shout", false, "use capitals")
	fs.Parse([]string{"-name", "Asha", "-shout"})
	msg := "hello, " + *name + "!"
	if *shout {
		msg = strings.ToUpper(msg)
	}
	fmt.Println(msg)
}
""", 'HELLO, ASHA!\n', 'Define the flags before Parse, then read them with *name and *shout.')}
''', kw=['beginner', 'expert', 'flags task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>flag</b>: Int, Bool, String, Duration return pointers. Parse stops at the first non flag. Args holds the rest.',
    '<b>Subcommands</b>: first word plus a FlagSet each. Cobra for big tools.',
    '<b>Exit codes</b>: 0 success, non zero failure, 2 for usage. os.Exit only in main.',
    '<b>Unix habits</b>: read stdin, write stdout, errors to stderr, stop on Ctrl+C with NotifyContext.',
    '<b>Ship</b>: go:embed, -ldflags "-s -w -X main.version=...", GOOS and GOARCH, GoReleaser.'],
    'Building real systems 3.2: Docker and the cloud.')}
''', kw=['summary'])

K.quiz('e', 'Which package parses -port 9000?', ['os', 'flag', 'fmt', 'cli'], 1, 'flag.', 'Standard library.')
K.quiz('e', 'What does fs.Int return?', ['An int', 'A pointer to an int', 'An error', 'A string'], 1, 'Pointer.', 'Filled in by Parse.')
K.quiz('e', 'Exit code for success?', ['1', '0', '2', '-1'], 1, 'Zero.', 'Anything else is failure.')
K.quiz('e', 'Which famous tool is written in Go?', ['ls', 'kubectl', 'grep', 'vim'], 1, 'Kubernetes CLI.', 'Also docker, terraform, gh.')
K.quiz('m', 'Parsing "serve -v": what happens to -v?', ['Parsed as true', 'It stays in Args because parsing stopped at serve', 'Error', 'Ignored'], 1, 'Stops at first non flag.', 'Put flags first.')
K.quiz('m', 'Exit code from the flag package on a bad flag?', ['0', '1', '2', '127'], 2, 'Usage error.', 'With ExitOnError.')
K.quiz('m', 'Why keep os.Exit only in main?', ['Speed', 'os.Exit skips deferred calls', 'Style', 'It panics'], 1, 'No defers.', 'Return codes from run().')
K.quiz('m', 'Where should error messages go?', ['stdout', 'stderr', 'A file', 'Nowhere'], 1, 'stderr.', 'Pipes carry only real output.')
K.quiz('h', 'What does //go:embed banner.txt do?', ['Reads at runtime', 'Stores the file in the binary at build time', 'Downloads it', 'Compresses it'], 1, 'Build time.', 'string, []byte or embed.FS.')
K.quiz('h', 'What does -ldflags "-X main.version=1.4.2" do?', ['Optimises', 'Sets the string variable main.version at link time', 'Signs', 'Strips'], 1, 'Stamp.', '-s -w shrink.')
K.quiz('x', 'Interview: how do you test a CLI easily?', ['Run it by hand', 'Put logic in run(args, stdout) int and test it with fake args and a buffer', 'Only end to end', 'You cannot'], 1, 'Testable shape.', 'main just calls os.Exit(run(...)).')

K.calc('e', 'Args "-port 9000 -v serve ./public". How many words are left in Args?', '2', 'After the flags.', ['-port 9000 is one flag.', '-v is one flag.', eq('serve and ./public: 2')], check=2)
K.calc('e', 'Ctrl+C sends signal 2. Shell exit code is 128 plus the signal. Code?', '130', '128 + 2.', ['Signal number 2 is SIGINT.', '128 + 2.', eq('130')], check=130)
K.calc('m', 'Text "go is simple" and "and fast to build". Words?', '7', 'Count each line.', ['3 words.', '4 words.', eq('7')], check=7)
K.calc('m', 'Same text: bytes counted as line length plus 1 for each newline?', '31', 'Sum.', ['12 + 1 = 13.', '17 + 1 = 18.', eq('31')], check=31)
K.calc('h', 'Build for 3 systems and 2 processors each. Binaries?', '6', 'Multiply.', ['windows, darwin, linux.', 'amd64 and arm64.', eq('3 &times; 2 = 6')], check=6)
K.calc('h', 'banner.txt is "Welcome to Brainy Bytes CLI v1.0" plus a newline. Length?', '33', 'Count.', ['The text is 32 characters.', 'Plus the newline.', eq('33')], check=33)

K.must('Flags', 'fs := flag.NewFlagSet(name, flag.ContinueOnError), fs.Int, Bool, String, Duration, fs.Parse(os.Args[1:]), fs.Args().')
K.must('Structure', 'func run(args []string) int, main calls os.Exit(run(os.Args[1:])). Subcommands by first word.')
K.must('Unix habits', 'Read os.Stdin, write os.Stdout, errors to os.Stderr. 0 ok, 1 fail, 2 usage, 130 Ctrl+C.')
K.must('Signals and files', 'signal.NotifyContext(ctx, os.Interrupt). //go:embed file into string, []byte or embed.FS.')
K.must('Shipping', 'GOOS=linux GOARCH=arm64 go build -ldflags="-s -w -X main.version=1.0". go version -m. GoReleaser.')

T = K.topic(
    slug='go-cli', topic='go-cli', step=(2, 'Services and tools', 'go-w2', 'gRPC, command line tools and containers.', 'Advanced'),
    title='Command line tools', short='CLI tools', badge='2.2', minutes=40,
    lead='Build command line tools like the ones you use every day: flags with the flag package, subcommands and exit codes, pipes and Ctrl+C handling, embedded files, version stamps and cross platform releases.',
    desc='Go command line tools, flag package Int Bool String Duration Parse Args, FlagSet subcommands, exit codes os.Exit, stdin stdout stderr pipes, signal.NotifyContext Ctrl+C, go:embed, ldflags -X version, cross compile GOOS GOARCH, Cobra, GoReleaser',
    summary='Flags, subcommands, exit codes, pipes, embed and shipping Go CLIs.',
    keywords=['CLI', 'flag', 'subcommands', 'go:embed', 'GoReleaser'],
    recap='<p>Parse flags, return exit codes, play well with pipes and signals, and ship one binary per system.</p>',
    added='2026-12-04')
