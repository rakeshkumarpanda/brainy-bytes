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
<h3>The penknife in the drawer</h3>
<p>There are tools that one has to plug in, set up and learn about. And there is the penknife. You take it out of the drawer, open it, and it cuts. It does not ask which power socket you have.</p>
<p>A command line tool is a penknife. You type a word, it does something, it is finished. <code>docker</code>, <code>kubectl</code>, <code>terraform</code>, <code>gh</code>, and also the command <code>go</code> itself are written in Go. This is not a coincidence. With other languages whoever wants to use the tool first has to install the language, in the right version. With Go they get one file. They put it in a folder and it runs. It is there within milliseconds, and from one laptop you can build it for Windows, macOS and Linux.</p>
<h3>How the tool understands you</h3>
<p>&ldquo;A coffee, large, with milk, please, and also a croissant.&rdquo; The first are wishes about how, the last is something else. The woman at the counter knows the wishes that there are: size, milk, sugar. If you do not say anything, then it is medium with no milk.</p>
<p>The words after the name of a program are such an order. The ones with a dash are called flags, they say how. What is left over says what.</p>
{viz('goflags')}
<h3>Reading one word after another</h3>
<p>In the animation somebody typed <code>-port 9000 -v serve ./public</code>. First the defaults stand there: port 8080, v off, name &ldquo;site&rdquo;. Then <code>-port</code> comes, and since a port is a number, the next word belongs to it. Then <code>-v</code>. It is a switch, on or off, and needs nothing more. Then <code>serve</code>. This has no dash. Here the reading of the flags stops. <code>serve</code> and <code>./public</code> stay behind for you.</p>
<p>Try the third tip, <code>serve -v</code>. The v is not recognised! It comes after a normal word. With many other tools this works, with the package in the standard library it does not. Sooner or later a user will write to you about it. Then the fourth, <code>-port abc</code>. It says what is wrong, shows the help and ends with a 2.</p>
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
<h3>The same thing in code</h3>
<p><code>fs.Int("port", 8080, "port to listen on")</code>: name, default, explanation. What comes back is a pointer, because the value is only filled in later, during <code>Parse</code>. For this reason there is an asterisk in front of it when printing.</p>
<p><code>9000 true site 30s</code>. The name was not given, so &ldquo;site&rdquo; stayed. <code>--timeout=30s</code> with two dashes and an equals sign works just as well. And a duration understands <code>30s</code> by itself. Whoever asks for a plain number here gets the question, &ldquo;Seconds or milliseconds?&rdquo;</p>
<p><code>rest: [start ./public] 2</code>. Two words that are left over.</p>
<p>The explanation in the third place is not decoration. From it <code>-h</code> makes the help page. In half a year you will be the first to read it.</p>
<h3>Who may have the last word</h3>
<p>A setting can come from several places. From a file in the home directory. From an environment variable. From a flag. What if they contradict each other? There is a custom that nearly all tools follow. The flag wins, since the person has just typed it. Then the environment variable. Then the file. And right at the bottom the default.</p>
<p>Whoever types something has thought of it now. Whoever wrote it in the file has perhaps forgotten it. If your tool does it differently, then somebody will sit in front of it for an hour, type <code>-port 9000</code>, and see 8080 each time. Print with <code>-v</code> where each value has come from, and this hour becomes a minute.</p>
''', kw=['command line', 'CLI', 'flag package', 'flag.Int', 'flag.Parse', 'os.Args'])

K.lesson('sub', 'Subcommands and exit codes', f'''
<h3>One counter with several windows</h3>
<p>In a post office there is one door. Behind it one says, &ldquo;Parcel&rdquo;, and then one is asked different questions from those for &ldquo;savings book&rdquo;. <code>git commit</code> has different flags from <code>git push</code>. The first word decides which window it is.</p>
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
<h3>Going through the four calls</h3>
<p><code>add buy milk</code>. The first word is add. Then the window for add has a look at the rest, finds no flag, and joins the words: &ldquo;buy milk&rdquo;. Result 0.</p>
<p><code>add -urgent pay rent</code>. Now there is a flag. It is taken out, and &ldquo;[!]&rdquo; is put in front. Again 0.</p>
<p><code>list</code> shows both, with numbers from 1, since people do not count from 0.</p>
<p><code>remove</code> does not exist. It says so and gives back 1.</p>
<p>Look at how it is built. <code>run</code> gets a list of words and gives back a number. It does not end the program itself. <code>main</code> would be a single line, <code>os.Exit(run(os.Args[1:]))</code>. This is why one can test <code>run</code>, as the example does, with four calls one after the other. If <code>os.Exit</code> were in the middle, the first test would take the test program with it.</p>
{table(['Exit code', 'Usual meaning'], [
    ['0', 'Success'],
    ['1', 'General failure'],
    ['2', 'Wrong usage (the flag package uses it for bad flags)'],
    ['130', 'Stopped with Ctrl+C on Unix shells (128 + signal 2)']])}
<h3>The number that nobody sees</h3>
<p>When a program ends it leaves a number behind. 0 means, &ldquo;All is well.&rdquo; Anything else means that something is wrong. You do not see it. But other programs do. If in a script it says, &ldquo;Run the tests and then put the new version online,&rdquo; then this small number is what decides whether the second thing takes place.</p>
<p>A tool that prints &ldquo;Error!&rdquo; in red and ends with 0 is dangerous. The person sees red. The script sees &ldquo;all is well&rdquo; and carries on. On Linux and macOS you can look at the number with <code>echo $?</code>.</p>
<h3>Two mouths</h3>
<p>A program has two exits. Standard output is for the result. Standard error is for everything that it wants to tell a person: warnings, progress, mistakes. On the screen both look the same. The difference only appears when somebody writes <code>tool list &gt; file.txt</code>. Then the result lands in the file, and the message remains on the screen. If you mix the two of them up, then in the middle of the list with the prices there is the sentence &ldquo;Please wait...&rdquo;.</p>
{note('Keep os.Exit in main only. It skips deferred functions, so a run function that returns a code is easier to test and cleans up properly.', 'warn')}
<h3>Help that really helps</h3>
<p>Compare two messages. &ldquo;Invalid argument.&rdquo; And: &ldquo;unknown command &rdquo;remvoe&ldquo;. Did you mean &rdquo;remove"? Run <code>todo help</code> to see all commands." With the first one somebody goes to look for the instructions. With the second one they have already carried on.</p>
<p>A good error message says three things. What went wrong, with what was typed in quotation marks. Why. And what one can do now. If you type something wrong yourself, look at your own message as if you had never seen the tool. Would you know what to do? If not, then write one more sentence. In the entire tool there is hardly a place where five minutes bring so much.</p>
''', kw=['subcommands', 'FlagSet', 'exit codes', 'os.Exit', 'stderr', 'Cobra'])

K.lesson('pipe', 'Pipes, signals and embedded files', f'''
<h3>The bucket chain</h3>
<p>Three people stand in a row. The first fetches, the second washes, the third stacks. Each can do only one thing, and does it well. They do not have to know each other. It is enough that one passes on what the next one can take hold of.</p>
<p>On the command line this is a pipe, the vertical stroke. <code>cat file | sort | uniq</code>. What comes out of one goes into the next. For your tool to be able to stand in this row, it has to read from standard input and write to standard output, line by line.</p>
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
<h3>A tool for counting</h3>
<p>It is a copy of <code>wc</code>, which has existed since 1971. It reads a line, counts it, counts the words with <code>strings.Fields</code>, and the characters. The plus 1 is for the line break that the Scanner takes away.</p>
<p>The input is &ldquo;go is simple&rdquo; and &ldquo;and fast to build&rdquo;. 2 lines, 3 plus 4 are 7 words. 12 plus 1 and 17 plus 1 makes 31. Check it by counting. Then enter a text of your own.</p>
<p>One catch: <code>len(line)</code> counts bytes. With &ldquo;café&rdquo; there are 5 and not 4. The real wc also has two different switches for this, <code>-c</code> and <code>-m</code>. You remember why from the chapter on strings.</p>
{sh(['$ printf "go is simple\\nand fast to build\\n" | ./wc', '2 7 31'], 'Using it in a pipe')}
<h3>The rucksack once more</h3>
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
<p>The text of the banner lies in a file, and with <code>//go:embed</code> it gets into the program when it is built. The length is 33, although one only sees 32 characters. The line break at the end is part of it. With <code>TrimSpace</code> it is gone when printing. Such an invisible character at the end of a file has already caused quite a few people a lot of trouble, above all with passwords that are read from a file.</p>
<p>For a tool this is ideal: an example of the settings, a help text, a template. Everything is in the one file.</p>
<h3>Stopping without a mess</h3>
<p>Somebody presses Ctrl+C. Without any precautions the program is dead immediately, in the middle of writing. Half a file remains.</p>
{gofile('signal.go', """
ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
defer stop()
if err := process(ctx, files); errors.Is(err, context.Canceled) {
	fmt.Fprintln(os.Stderr, "stopped by user")
	os.Exit(130)
}
""", {1: 'ctx is cancelled when the user presses Ctrl+C.',
      3: 'Long work checks ctx.Done() and returns early.'}, title='Stopping cleanly on Ctrl+C')}
<p><code>signal.NotifyContext</code> turns the key press into a context. The work looks at it from time to time, &ldquo;should I stop?&rdquo;, finishes writing the line, cleans up and leaves. The 130 at the end is an agreement among the shells: 128 plus 2, and 2 is the number of the signal from Ctrl+C. In this way a script can tell whether somebody interrupted it or whether something really went wrong.</p>
<p>If you write a file, write it under a different name first and rename it at the very end. Renaming happens in one go. Then there is either the old one or the new one, and never half of one.</p>
<h3>Is a person sitting there or a program</h3>
<p>If you call <code>ls</code> on its own, it shows several columns, in colour. If you write <code>ls | cat</code>, then there is one name per line and no colour. It has noticed that nobody is looking, and that the next one in the chain needs lines.</p>
<p>Your tool can do this too. <code>term.IsTerminal</code> from the package <code>golang.org/x/term</code> says whether there is a screen at the other end. Colours, progress bars and the question &ldquo;Are you sure?&rdquo; only belong there. If in a script that is running at night a program asks &ldquo;Are you sure? y/n&rdquo;, then it waits until the morning. So for each question there should also be a flag, <code>-yes</code>, with which one can answer it beforehand.</p>
''', kw=['stdin', 'pipes', 'signal.NotifyContext', 'Ctrl+C', 'go:embed', 'embed.FS'])

K.lesson('ship', 'Building and shipping your tool', f'''
<h3>Labels on the jars</h3>
<p>Somebody rings up. &ldquo;Your program does not work.&rdquo; The first question is, &ldquo;Which version?&rdquo; If the answer is &ldquo;the one from the website, I think&rdquo;, then it will be a long afternoon. Jam without a date on it is the same thing.</p>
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
<h3>A number from outside</h3>
<p>In the code it says <code>var version = "dev"</code>. Start it as usual and it says <code>hello version dev</code>. Then once more, with <code>-ldflags="-X main.version=1.4.2"</code>, and it says 1.4.2. The linker, which joins everything together at the end, has replaced the text. Not one line in the code was changed.</p>
<p>It has to be a <code>var</code> and a <code>string</code>, on the outermost level. With <code>const</code> nothing happens, and there is no error message either. If you are puzzled why it still says &ldquo;dev&rdquo;, look there first.</p>
{sh(['$ GOOS=windows GOARCH=amd64 go build -o hello.exe .',
     '$ GOOS=darwin  GOARCH=arm64 go build -o hello-mac .',
     '$ GOOS=linux   GOARCH=arm64 go build -ldflags="-s -w" -o hello-pi .',
     '$ go version -m ./hello-pi        # shows the module path and versions inside',
     '$ goreleaser release --clean       # build, archive, checksum and publish'], 'Cross compiling and releasing')}
<h3>Five commands for the whole world</h3>
<p>Two small words in front, <code>GOOS</code> and <code>GOARCH</code>, and from your laptop you get a program for Windows, one for a new Mac, one for a Raspberry Pi. No second computer, no virtual machine. For whoever did this in C twenty years ago, this is hard to believe.</p>
<p>It has one condition: no C may be involved. As soon as a package needs C, you also need a C compiler for each of the targets. So look for the version in pure Go. The sqlite from the chapter on databases was one.</p>
<p><code>go version -m</code> looks into a finished program and says which packages in which version are inside. If a security hole is reported in one of them, then you know in one second whether you are affected.</p>
<p>GoReleaser puts all of this together: building for all the systems, packing, checksums, and publishing. The checksum is a fingerprint. With it, whoever downloads the file can check that nobody has exchanged it on the way.</p>
<h3>The first five minutes of a stranger</h3>
<p>Somebody finds your tool. How long is it until it does something useful for the first time? Download, unpack, on the Mac a warning because it is not signed, move it into a folder that is in the path, open a new window, read the help. Each of these steps loses some of the people.</p>
<p><code>go install example.com/tool@latest</code> is one line, for everybody who has Go. For the others <code>brew install</code>, and GoReleaser prepares this. In the README the very first example should be one that one can copy and that works without any preparation. Give the page to a friend, and watch without saying anything. At the place where they hesitate, there you have something to do.</p>
''', kw=['cross compile', 'GOOS', 'GOARCH', 'ldflags', 'version stamping', 'GoReleaser'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Read os.Args and simple flags, print results.</p>',
        '<p>Subcommands with FlagSet, exit codes, stdin and stdout, errors on stderr.</p>',
        '<p>Signals with NotifyContext, go:embed, version stamping, cross compiling.</p>',
        '<p>Cobra or urfave/cli with completion, config files and env vars, GoReleaser pipelines, signed releases.</p>')}
{grow('Parse flags.', 'Build a real tool.', 'Ship it everywhere.')}
<h3>When a library is worth it</h3>
<p>With three subcommands the standard library is enough, as you have seen, in 30 lines. With 40 subcommands you want help pages for each, completion with the tab key, flags that apply to all of them, and suggestions, &ldquo;did you mean list?&rdquo;. This is what Cobra is for. kubectl, Hugo and gh use it.</p>
<p>The dividing line lies at about five to eight commands. Before that Cobra is more code than your tool itself.</p>
<p>And something about speed. A tool that starts in 5 thousandths of a second can be called in a loop over 2,000 files, and this takes 10 seconds. One in another language, with a start of 300 thousandths, takes 10 minutes. With a single call nobody notices the difference.</p>
<h3>A second example: the bell in the workshop of Mr Abdulrahman</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the island of Zanzibar Juma Abdulrahman has a workshop where wooden doors are carved. The orders come by telephone, and an apprentice writes them on slips. At first he wrote everything as people said it. &ldquo;A door for my aunt, you know, large, but not too large, the pattern like the neighbours.&rdquo;</p>
<p>Juma made up a rule. First what is to be done: new, repair or paint. Then the wishes with a dash in front, and after that for whom. &ldquo;New, dash teak, dash 210 high, for Mwanaidi.&rdquo; If the height was missing, then it was 200, since this is what nearly all are. If somebody said &ldquo;dash wood&rdquo;, then the apprentice asked &ldquo;which?&rdquo;, and did not write anything until there was an answer. In the first week someone had said &ldquo;dash height tall&rdquo;, and the door was planed for three days before anyone asked what tall was.</p>
<p>&ldquo;Repair&rdquo; is a different window. There one asks about hinges, and nobody asks about the pattern. One day somebody wanted to &ldquo;return&rdquo; one. &ldquo;We do not have that,&rdquo; said the apprentice, and he wrote a red slip. The red ones went on a separate nail. In the beginning everything hung on one nail, and one morning Hamisi began to carve the note, &ldquo;The customer is angry, please ring&rdquo;.</p>
<p>Behind the workshop stands a chain of people. One saws, one planes, one carves, one oils. The one who planes does not know who sawed, and does not care. He takes whatever is a board. When Juma&rsquo;s nephew came, who wanted to paint first and then saw, the chain stood still.</p>
<p>When someone has finished, there is a bell. One ring: good, the next one can start. Two: something is wrong, stop. A new carver called out, &ldquo;Oh no, a crack!&rdquo;, and rang once out of habit. The one with the oil heard one ring and began to oil. The door had to be thrown away. &ldquo;Shout what you like,&rdquo; said Juma, &ldquo;but it is the bell he listens to.&rdquo;</p>
<p>In the evening he claps his hands. Nobody drops the chisel. Everyone finishes the flower they are working on, wipes the bench and leaves. A half carved flower cannot be continued by anyone the next day.</p>
<p>And at the very bottom of each door, where nobody looks, there is a small number burnt in: the year, the door, the wood. In June a hotel from Pemba rang, &ldquo;One of your doors is warping.&rdquo; &ldquo;What does it say at the bottom?&rdquo; &ldquo;19-044-M.&rdquo; Mango wood, from the rainy year. Juma looked up who had got the other six, and rang them before they rang him.</p>
<h3>A wrong belief</h3>
<p>&ldquo;My tool is only for me, so it does not need any help and no exit code.&rdquo; In three months you will have forgotten which flag it was. Then you will put it into a script that runs at night, and it will fail there without anybody noticing. The two things cost ten minutes together. Nearly every widely used tool began with somebody who said, &ldquo;This is just for me.&rdquo;</p>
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
<p>Take three commands that you use, <code>git</code>, <code>ls</code> or <code>go build</code>, and take one call apart each time. What is the subcommand? Which are flags with a value, which are switches? What is left over?</p>
<p>Then type a command that works and after it <code>echo $?</code>, and then one that goes wrong, and the same again. And finally, write something that fails with <code>&gt; file.txt</code> after it. What is on the screen, and what is in the file? Now you know which mouth it used.</p>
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
