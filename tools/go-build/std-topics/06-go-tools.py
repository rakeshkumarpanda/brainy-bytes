# Standard library 3.1: the Go tools. Checked against the go command documentation (go fmt, go vet and its analyzers
# printf, copylocks, unreachable, lostcancel, go doc, go build with GOOS and GOARCH, go mod tidy, the tool directive in
# go.mod added in Go 1.24), the Go 1.26 release notes (go fix rebuilt on the analysis framework with modernizers such
# as any, range over int, min and max, strings.SplitSeq), runtime/pprof and go tool pprof, govulncheck
# (golang.org/x/vuln), staticcheck, golangci-lint, the Delve debugger and gopls. The vet, fix and pprof runs shown are
# real runs with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-tools')
K = Kit()

MOD = """
module example.com/shop

go 1.27
"""

K.lesson('why', 'A toolbox that comes with Go', f'''
<h3>The carpenter&rsquo;s wall</h3>
<p>In a carpenter&rsquo;s workshop the tools hang on the wall. A spirit level shows whether something is crooked. With a square one sees whether a corner is right. With a lamp one shines along the surface and sees each scratch. None of them builds anything. But without them the table would wobble, and the carpenter would only learn of it from the customer.</p>
<p>With Go some of these are supplied, and others are fetched with one command. In this chapter you will go along the wall.</p>
{viz('gotools')}
<h3>Who finds what</h3>
<p>In the animation there is a project with several mistakes, and you choose which. Then the tools go over it one after the other, in the order in which one does it before each release.</p>
<p>gofmt says nothing. <code>go vet</code> finds a <code>%d</code> with a text behind it. staticcheck says nothing. <code>go test -race</code> finds two who are writing into a map at the same time. govulncheck finds nothing. And <code>go fix</code> finds something that one writes differently today.</p>
<p>Now tick all of them. Each one is found by a different tool. This is the message. None of them can do everything, just as with a spirit level one cannot see a scratch.</p>
{table(['Tool', 'Catches or does', 'Comes with Go'], [
    ['<code>gofmt</code>, <code>go fmt</code>', 'One standard layout for all code', 'yes'],
    ['<code>go vet</code>', 'Printf mistakes, copied locks, lost cancel functions, unreachable code', 'yes'],
    ['<code>go fix</code>', 'Updates old code to modern Go (rebuilt in Go 1.26)', 'yes'],
    ['<code>go test -race</code>', 'Data races while the program runs', 'yes'],
    ['<code>go tool pprof</code>', 'CPU and memory profiles', 'yes'],
    ['<code>go doc</code>', 'Documentation in the terminal', 'yes'],
    ['<code>staticcheck</code>', 'Many more bug and style checks', 'no, honnef.co/go/tools'],
    ['<code>golangci-lint</code>', 'Runs dozens of linters at once', 'no'],
    ['<code>govulncheck</code>', 'Known vulnerabilities that your code really calls', 'no, golang.org/x/vuln'],
    ['<code>dlv</code> (Delve)', 'Debugger: breakpoints, stepping, variables', 'no'],
    ['<code>gopls</code>', 'Language server behind VS Code, GoLand and others', 'no']])}
<h3>Why machines should do it</h3>
<p>One could also look out for all of this when a colleague reads your code. But the attention of people is a scarce thing. If somebody has just pointed out twelve missing spaces, they do not have the strength any more for the question of whether the whole thing makes sense. Let the machines do what machines can do. Then there is room for people to do what only they can do.</p>
<h3>Who gets to see what</h3>
<p>There is an order in time as well. What the editor shows while typing costs you nothing. The language server <code>gopls</code> puts a wavy line under it, and you repair it before the thought is finished. What the build server finds costs ten minutes and a walk back into something with which you were already done. What a colleague finds costs two people&rsquo;s time. What a customer finds costs money and trust.</p>
<p>Each tool therefore belongs as far forward as possible. Set up the editor first. If something still arrives at the build server, then it is the net underneath, and not the place where one learns of it.</p>
''', kw=['go tools', 'gofmt', 'go vet', 'staticcheck', 'golangci-lint', 'govulncheck', 'Delve'])

K.lesson('vet', 'go vet: code that compiles but is wrong', f'''
<h3>The proofreader</h3>
<p>A sentence can be spelled correctly and still be nonsense. &ldquo;The dog ate the Tuesday.&rdquo; The spell checker is satisfied. A proofreader raises an eyebrow.</p>
<p>The compiler is the spell checker. It checks the rules. <code>go vet</code> is the proofreader. It asks, &ldquo;Did you really mean this?&rdquo;</p>
{gomodule('vet', {'go.mod': MOD, 'main.go': """
package main

import (
	"context"
	"fmt"
	"sync"
	"time"
)

type Counter struct {
	mu sync.Mutex
	n  int
}

func show(c Counter) {
	fmt.Println(c.n)
}

func greet() {
	fmt.Println("hello")
	return
	fmt.Println("never runs")
}

func main() {
	fmt.Printf("total %d rupees\\n", "120")
	var c Counter
	show(c)
	ctx, _ := context.WithTimeout(context.Background(), time.Second)
	_ = ctx
	greet()
}
"""}, cmd=(('go', 'vet', '.'),), want_error=True, notes={
    'main.go': {15: 'Passing Counter by value copies its mutex.',
                22: 'Code after return never runs.',
                26: '%d with a string argument.',
                29: 'The cancel function is dropped, so the timer leaks.'}},
    title='go vet finds four bugs the compiler accepts (real output)')}
<h3>Four raised eyebrows</h3>
<p>The first: <code>Printf format %d has arg "120" of wrong type string</code>. This would have printed <code>%!d(string=120)</code>. One only sees it when somebody looks at this line.</p>
<p>The second: <code>unreachable code</code>. After a <code>return</code> there is another line. It is never carried out. Mostly somebody had wanted to try something out and forgot the return in there. In the worst case the line below it was the important one.</p>
<p>The third counts twice, once at the function and once at the call: <code>passes lock by value</code>. A struct with a lock in it is copied. The copy has a lock of its own. So two people have one key each to different doors and believe that they are protected from each other. This would have been a race that shows up once a month.</p>
<p>The fourth: the cancel function is thrown away with an underscore. <code>to avoid a context leak</code>. You know this from the chapter on contexts.</p>
<p>All four can be built. All four would have gone out to the customers. It takes less than a second to find them.</p>
<h3>It is already running</h3>
<p>If you call <code>go test</code>, a small part of vet runs along with it, those checks that are practically never wrong. If somebody asks you why a test does not start although the code can be built, then this is often the reason. For the whole of it, call <code>go vet ./...</code>.</p>
<h3>When it is mistaken</h3>
<p>vet is careful and says only what is very probably wrong. Other linters are bolder and are sometimes mistaken. One can then write a comment behind the line, <code>//nolint:errcheck</code>, and it is quiet.</p>
<p>Make a rule of it: never without a reason. <code>//nolint:errcheck // closing after reading, nothing can be lost here</code>. In a year somebody will stand in front of it and will want to know whether it was thought through or whether somebody was in a hurry. If in a project there are 300 such comments without a reason, then the tool is either set up wrongly, or nobody is listening to it any more. Both can be repaired. Switch off the rule for all if you do not want it, instead of 300 times individually.</p>
''', kw=['go vet', 'printf check', 'copylocks', 'lostcancel', 'unreachable'])

K.lesson('fmtfix', 'gofmt, go fix and staying modern', f'''
<h3>No arguments about the seating order</h3>
<p>In many teams people argue about whether a bracket belongs at the end of a line or at the beginning of the next. For years. There are friendships that did not survive it.</p>
<p>In Go there is one form, and a program that brings it about. <code>gofmt</code>. Nobody finds all of it beautiful. But it is the same everywhere. There is a saying by Rob Pike: &ldquo;Gofmt&rsquo;s style is no one&rsquo;s favorite, yet gofmt is everyone&rsquo;s favorite.&rdquo; If you open somebody else&rsquo;s program, from Google or from a student in Lima, it looks like yours. After a week you no longer see the form at all. You only see what it does.</p>
<p>Set your editor so that it does it when saving. Then you never have to think about it again.</p>
{gomodule('fix', {'go.mod': MOD, 'main.go': """
package main

import (
	"fmt"
	"strings"
)

func show(v interface{}) {
	fmt.Println(v)
}

func main() {
	for i := 0; i < 3; i++ {
		show(i)
	}
	parts := strings.Split("a,b,c", ",")
	for _, p := range parts {
		show(p)
	}
	m := 5
	if m > 10 {
		m = 10
	}
	show(m)
}
"""}, cmd=(('go', 'fix', '-diff', '.'),), want_error=True, notes={
    'main.go': {8: 'Old spelling of the empty interface.',
                13: 'A classic counting loop.',
                16: 'Builds a whole slice only to loop once over it.',
                21: 'A hand written clamp.'}},
    title='go fix -diff shows the modern version (real Go 1.27.4 output)')}
<h3>Moving with the times</h3>
<p>A language gets better. What one wrote in 2015 still works, but today there is a shorter way. <code>go fix</code> knows these ways and rewrites them. With <code>-diff</code> it only shows what it would do. A minus in front means gone, a plus means new.</p>
<p><code>interface{{}}</code> becomes <code>any</code>. The same thing, shorter. The counting loop becomes <code>range 3</code>. <code>strings.Split</code> becomes <code>SplitSeq</code>, since the list was only needed for going through it once, and the belt from the chapter on iterators does this without a list. Four lines with an <code>if</code> become <code>min(5, 10)</code>.</p>
<p>None of these changes makes the program do something different. This is the promise. So one can let it run over a large, old project, look through it, and in the evening it is ten years younger. Do it in a step of its own. If you mix it with a new feature, then nobody can find the one important line among 600 changed ones.</p>
{sh(['$ gofmt -l .          # list files that are not formatted',
     '$ gofmt -w main.go    # rewrite a file in place',
     '$ go fix ./...        # apply the modernizers',
     '$ go mod tidy         # add missing and remove unused modules'], 'Keeping code tidy')}
<h3>A nice side effect for reviewing</h3>
<p>Because the form is fixed, a change shows only what has really changed. Without this somebody saves a file, their editor puts in spaces instead of tabs, and suddenly all 800 lines are red and green. Nobody can find the one line in it on which it depends.</p>
<p>With imports there is <code>goimports</code>, a sister of gofmt. It enters missing imports and takes out those that are not used. In Go an unused import is an error, you remember. With this tool you never notice anything of it. You write <code>strings.ToUpper</code>, save, and at the top the import is already there.</p>
''', kw=['gofmt', 'go fix', 'modernizers', 'Go 1.26', 'go mod tidy'])

K.lesson('pprof', 'Profiling with pprof', f'''
<h3>The heating bill</h3>
<p>The heating is expensive. You could replace the windows on a hunch. Or you borrow a heat camera and look. The windows are fine. The door to the cellar is glowing red.</p>
<p>When a program is slow, everybody has a hunch. Most hunches are wrong, and this also goes for people with twenty years of experience. A profiler is the heat camera. About a hundred times per second it looks at what is just being done and makes a mark. After a minute there are 6,000 marks, and one can see where they pile up.</p>
{gomodule('prof', {'go.mod': MOD, 'join.go': """
package shop

import "strings"

func JoinPlus(n int) string {
	s := ""
	for range n {
		s += "x"
	}
	return s
}

func JoinBuilder(n int) string {
	var sb strings.Builder
	for range n {
		sb.WriteString("x")
	}
	return sb.String()
}
""", 'join_test.go': """
package shop

import "testing"

func BenchmarkJoinPlus(b *testing.B) {
	for b.Loop() {
		JoinPlus(2000)
	}
}

func BenchmarkJoinBuilder(b *testing.B) {
	for b.Loop() {
		JoinBuilder(2000)
	}
}
"""}, cmd=(('go', 'test', '-run', 'x', '-bench', '.', '-benchmem', '-benchtime', '300x', '-cpuprofile', 'cpu.out', '.'),
           ('go', 'tool', 'pprof', '-top', '-nodecount', '6', 'cpu.out')),
    title='A benchmark with -cpuprofile, then go tool pprof -top (real run)')}
<h3>Reading the measurement</h3>
<p>A text of 2,000 characters is built. With plus it takes 804,690 nanoseconds, with the builder 2,780. Nearly 290 times as fast. 2.1 megabytes of memory against 5 kilobytes. 1,999 trips to the store against 10.</p>
<p>Check this with your head. With plus everything is copied anew for each character. On average 1,000 characters, 2,000 times, so 2 million bytes. In the output it says 2,127,773. It fits. If a measurement and a calculation agree, then you have understood something.</p>
<p>Then comes the list of the profiler. At the top stands <code>runtime.memmove</code>, with 18 percent. This is the function that moves memory about. You have never called it. But who called it? The plus sign in your loop. This is how you read such a list. The name at the top is mostly not from you. You have to look for who sent it.</p>
<h3>flat and cum</h3>
<p>There are two columns, and one has to be able to tell them apart. <code>flat</code> is the time in the function itself. <code>cum</code> is the time in it and in everything that it calls. A boss has nearly nothing in flat and everything in cum. If you want to know which hand is working, look at flat. If you want to know who gave the order, look at cum.</p>
{table(['Profile', 'How to get it', 'Answers'], [
    ['CPU', '<code>-cpuprofile</code> or <code>/debug/pprof/profile</code>', 'Where is the time spent'],
    ['Heap', '<code>-memprofile</code> or <code>/debug/pprof/heap</code>', 'Who allocates memory'],
    ['Goroutine', '<code>/debug/pprof/goroutine</code>', 'Which goroutines are stuck and where'],
    ['Block and mutex', '<code>-blockprofile</code>, <code>-mutexprofile</code>', 'Where goroutines wait'],
    ['Trace', '<code>-trace</code> then <code>go tool trace</code>', 'A timeline of scheduling and GC']])}
<h3>The five kinds</h3>
<p>If something is slow and the processor is busy: the CPU profile. If something is slow and the processor is bored: then something is waiting. Block, mutex or trace. If the memory grows: heap. If the number of goroutines grows: goroutine. First look at which of these four cases you have. Many people make a CPU profile of a program that is waiting for a database, see nothing, and despair.</p>
{note('<code>go tool pprof -http=:8080 cpu.out</code> opens a web view with a flame graph. Since Go 1.21, a CPU profile saved as default.pgo in the main package also lets the compiler optimise the hot paths (profile guided optimisation).', 'tip')}
<h3>Going through a real case</h3>
<p>A server answers in 400 milliseconds, and it used to be 80. You fetch a CPU profile, 30 seconds, while it is under load. At the top there is <code>regexp.compile</code> with 61 percent. You did not know that you were compiling regular expressions at all.</p>
<p>You look at who calls it. A function that checks a postcode. In it the pattern is compiled anew each time, 2,000 times per second. In the chapter on errors it stood at the very top of the file, once at the start. Somebody had moved it into the function while tidying up. You move it back. 85 milliseconds.</p>
<p>Notice the order. First measured, then one place found, then one thing changed, then measured again. Whoever changes five things at once does not know afterwards which of them it was, and often one of the five made it worse.</p>
''', kw=['pprof', 'cpuprofile', 'flame graph', 'profiling', 'PGO'])

K.lesson('more', 'Security scans, linters and the debugger', f'''
<h3>Food from somebody else&rsquo;s kitchen</h3>
<p>You cook at home with care. But the sauce is from a jar. If the manufacturer recalls it because there is glass in it, then it concerns you, no matter how carefully you have cooked.</p>
<p>In your program nine tenths of the code are often from other people. When a hole is found in one of these packages, it is entered in a list. <code>govulncheck</code> compares your project with this list. And it is cleverer than others. It looks whether you call the broken function at all. If in the package there is a hole in a part that you never use, then it says so quietly, further down. This is why people take it seriously. A smoke detector that goes off with every piece of toast is unscrewed by the end of the week.</p>
{sh(['$ go install golang.org/x/vuln/cmd/govulncheck@latest',
     '$ govulncheck ./...                  # reports only vulnerable code you really call',
     '$ golangci-lint run ./...            # many linters in one pass',
     '$ go get -tool honnef.co/go/tools/cmd/staticcheck   # Go 1.24 tool directive',
     '$ go tool staticcheck ./...          # runs the pinned version',
     '$ dlv debug . -- --port 8080         # start the debugger',
     '(dlv) break main.go:25',
     '(dlv) continue',
     '(dlv) print total'], 'Scanners, linters and the debugger')}
<h3>Looking inside with the debugger</h3>
<p><code>dlv</code> stops a program in the middle. &ldquo;At line 25, please.&rdquo; Then you can look at what is in each variable, go on step by step, or see who called whom. In the editor these are a red dot beside the line and a button.</p>
<p>When does one take it and when does one take <code>Println</code>? If you have a guess, then one line printed is quicker. If you have no idea at all, or if it takes two minutes until the mistake appears, then the debugger. You stop once and can look at everything, instead of adding a new Println each time and waiting for two minutes.</p>
<h3>Everybody with the same tools</h3>
<p>If you have staticcheck in the version of March and your colleague that of August, then it complains with one and not with the other. Since Go 1.24 the tools can stand in the <code>go.mod</code>, with their version. <code>go get -tool ...</code> enters it, <code>go tool staticcheck</code> calls it. Whoever fetches the project has the same tools as you.</p>
{steps('A sensible CI pipeline for Go', ['gofmt -l . must print nothing.', 'go vet ./...', 'golangci-lint run (or staticcheck).', 'go test -race -cover ./...', 'govulncheck ./...', 'go build for each target, for example GOOS=linux GOARCH=arm64.'])}
<h3>The order is not an accident</h3>
<p>First what takes a second and is very often the reason. Last what takes minutes. If the formatting is wrong, then nobody has to wait for ten minutes of tests in order to learn of it. The first red light stops it. Build this once in the first week of a project. It takes an hour. After three years nobody dares any more, since 4,000 warnings would come at once.</p>
<h3>What a report from govulncheck looks like</h3>
<p>It says something like: vulnerability GO-2026-1234, in the package x, found in version 1.3.0, repaired in 1.3.2. And then the most valuable line: the path, from your function through two others to the broken one. So you see whether it can be reached at all from outside.</p>
<p>What do you do then? Nearly always <code>go get x@v1.3.2</code>, tests, finished. Ten minutes. If there is no repaired version yet, ask whether you can do without this one function. Or whether you can check beforehand what goes in. And look at the date. Such reports are not there because the author of the package was careless. They are there because somebody looked. A package without any reports is either very good, or nobody has ever looked at it.</p>
''', kw=['govulncheck', 'golangci-lint', 'staticcheck', 'Delve', 'tool directive', 'CI pipeline'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Format on save, run go vet and go test.</p>',
        '<p>Add golangci-lint and the race detector to CI, read go vet messages, use go doc.</p>',
        '<p>Profile with pprof, fix hot spots, run govulncheck, pin tools with the tool directive.</p>',
        '<p>Write custom analyzers, use PGO, trace scheduler issues with go tool trace, debug production with Delve and core dumps.</p>')}
{grow('Format and vet.', 'Lint and test in CI.', 'Profile, scan and debug deeply.')}
<h3>Introducing it into an old project</h3>
<p>You take over a program with 80,000 lines. You start golangci-lint, and it reports 3,200 things. What now?</p>
<p>If you repair all of them, then you will be busy for three weeks, and will build in some new mistakes along the way. If you switch it off, then it will be 3,300 next month. There is a third way. The tool can be told, &ldquo;Report only what is new since today.&rdquo; The old things stay. Whoever changes a file clears up what is lying around in it. After a year it is 900, and nobody has ever had a week of cleaning.</p>
<p>With two kinds one does not wait. Everything that the race detector reports and everything that govulncheck says about functions that you really call. These are not questions of taste.</p>
<h3>A second example: the piano workshop in Pleyel&rsquo;s old street</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Paris, Solène Marchetti repairs pianos. Customers come and say, &ldquo;It sounds wrong.&rdquo; More they cannot say.</p>
<p>She has a fixed order. First she wipes the dust off and pushes the keys straight. This takes five minutes. &ldquo;Why do you clean it before you know what is wrong?&rdquo; asks her apprentice. &ldquo;Because otherwise I will be looking at the dust.&rdquo; In four of ten cases it was a pencil that had fallen in.</p>
<p>Then she goes over it with an old list by her teacher. &ldquo;Hammer felt loose. Screw on the wrong side. Two strings on one pin.&rdquo; These are things with which a piano still plays. The customer would have played on it for a year and would have wondered why it goes out of tune each autumn.</p>
<p>The apprentice is certain that it is the strings. It always is the strings. He orders new ones, 240 euros, puts them on in two days, and it sounds as before. Solène holds a small listening device against the case, strikes one key a hundred times, and writes down where it hums. It hums the most at the soundboard. But the soundboard does nothing by itself, it only passes on what it is given. She follows it back. A foot of the piano was standing on a loose floorboard at the customer&rsquo;s. &ldquo;The thing that makes the noise,&rdquo; she says, &ldquo;is mostly not the thing that causes it.&rdquo;</p>
<p>A letter comes from a manufacturer. With a series of pins from 1988 the metal breaks. In the book she has 60 pianos with parts from this company. She does not ring all 60. She looks up in which ones these pins really hold a string. Eleven. She rings these the same evening. &ldquo;If I had alarmed all of them,&rdquo; she says, &ldquo;then next time nobody would pick up the phone.&rdquo;</p>
<p>Twice a year she goes through the older pianos in the hall and exchanges what one does differently today. Glue that no longer smells, felt that no longer gets eaten by moths. Not one of them sounds any different afterwards. This is exactly what she checks. &ldquo;If it sounds better, I have done something wrong. Then it was not the maintenance, it was a repair, and I would have had to tell somebody.&rdquo;</p>
<p>On the wall there is an outline in pencil for each tool. If somebody else works here, a colleague from Lyon for instance, they reach for the tuning fork without looking. &ldquo;It is in the same place as at mine,&rdquo; he says. &ldquo;Of course,&rdquo; says Solène. &ldquo;We argued about it once, twenty years ago, and since then never again.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;If all the tools are quiet, the program is right.&rdquo; They find what somebody has already seen a thousand times. Whether the discount is calculated from the net or the gross price is known to none of them. The tools take the known mistakes off your hands so that you have your head free for the new ones. They do not replace the tests, and the tests do not replace the question, &ldquo;Is this what the customer wanted?&rdquo;</p>
{task('builder', 'e', 'Use strings.Builder', '<p>Rewrite <code>stars</code> with a <code>strings.Builder</code> so it still prints <code>*****</code> and then <code>length: 1000</code>.</p>', """
package main

import "fmt"

func stars(n int) string {
	s := ""
	for range n {
		s += "*"
	}
	return s
}

func main() {
	fmt.Println(stars(5))
	fmt.Println("length:", len(stars(100)))
}
""", """
package main

import (
	"fmt"
	"strings"
)

func stars(n int) string {
	var sb strings.Builder
	sb.Grow(n)
	for range n {
		sb.WriteString("*")
	}
	return sb.String()
}

func main() {
	fmt.Println(stars(5))
	fmt.Println("length:", len(stars(1000)))
}
""", '*****\nlength: 1000\n', 'var sb strings.Builder, sb.WriteString inside the loop, return sb.String(). Grow(n) avoids regrowing.')}
''', kw=['beginner', 'expert', 'strings.Builder'])

K.lesson('recap', 'Chapter summary', f'''
<p>Make a table with two columns for your own profession or your household. On the left, checks that a machine could do, &ldquo;Is the cooker off?&rdquo; On the right, those for which a person is needed, &ldquo;Does it taste good?&rdquo; Most lists for checking have both mixed up, and that is why they are boring.</p>
<p>And answer: a program is slow, but the processor is at 3 percent. Which profile? Not the CPU one. It is waiting for something, so block, mutex or trace.</p>
{recap([
    '<b>gofmt</b> gives one layout. <b>go vet</b> catches Printf, copied lock, lost cancel and unreachable code bugs.',
    '<b>go fix</b> (Go 1.26) modernises code: any, range over int, min, SplitSeq.',
    '<b>pprof</b> shows where CPU and memory go. -cpuprofile, -memprofile, go tool pprof -top or -http.',
    '<b>govulncheck</b> reports vulnerable code you really call. <b>golangci-lint</b> bundles linters.',
    '<b>Delve</b> debugs. The <b>tool directive</b> (Go 1.24) pins tools in go.mod.'],
    'Standard library 3.2: structured logging with slog.')}
''', kw=['summary'])

K.quiz('e', 'Which tool gives all Go code the same layout?', ['go vet', 'gofmt', 'pprof', 'dlv'], 1, 'Format.', 'Editors run it on save.')
K.quiz('e', 'Which tool finds Printf verb mistakes?', ['gofmt', 'go vet', 'go build', 'go doc'], 1, 'Vet.', 'The printf analyzer.')
K.quiz('e', 'Which tool is the Go debugger?', ['gdb only', 'Delve (dlv)', 'pprof', 'gopls'], 1, 'Delve.', 'Used by VS Code and GoLand.')
K.quiz('e', 'Which flag runs tests with the race detector?', ['-cover', '-race', '-vet', '-bench'], 1, 'Race.', 'go test -race ./...')
K.quiz('m', 'Why does go vet warn about passing a struct with a sync.Mutex by value?', ['Slow', 'Copying a lock breaks it', 'Style', 'It is too big'], 1, 'copylocks.', 'Pass a pointer.')
K.quiz('m', 'What does go fix do since Go 1.26?', ['Formats code', 'Applies modernizers that update old patterns', 'Fixes all bugs', 'Updates modules'], 1, 'Modernizers.', 'Try go fix -diff first.')
K.quiz('m', 'What is special about govulncheck?', ['Scans images', 'Reports a vulnerability only if your code calls the affected function', 'Fixes code', 'Runs tests'], 1, 'Call graph.', 'Less noise.')
K.quiz('m', 'Which Go 1.24 feature pins tools in go.mod?', ['replace', 'The tool directive', 'toolchain', 'exclude'], 1, 'tool.', 'go get -tool, then go tool name.')
K.quiz('h', 'pprof top shows runtime.memmove high in JoinPlus. Meaning?', ['Network', 'Time spent copying strings again and again', 'GC is off', 'Disk'], 1, 'Copying.', 'strings.Builder fixes it.')
K.quiz('h', 'What is PGO in Go?', ['Package graph', 'Profile guided optimisation from a default.pgo CPU profile', 'A linter', 'A debugger'], 1, 'Go 1.21.', 'The compiler optimises hot paths.')
K.quiz('x', 'Interview: what would you put in a Go CI pipeline?', ['Only go build', 'gofmt check, go vet, linters, go test -race -cover, govulncheck, builds', 'Only tests', 'Manual review'], 1, 'Layers.', 'Cheap checks first.')

K.calc('e', 'go vet printed 5 messages, and the copied lock shows up twice (in show and in its call). How many different kinds of bug?', '4', 'Count kinds.', ['Printf %d with a string.', 'Copied lock, 2 messages.', 'Lost cancel.', 'Unreachable code.', eq('5 &minus; 1 = 4 kinds')], check=4)
K.calc('e', 'go fix changed how many patterns in the example?', '4', 'Count the hunks.', ['interface{} to any.', 'Loop to range 3.', 'Split to SplitSeq.', 'Clamp to min.', eq('4')], check=4)
K.calc('m', 'Building a string of n characters with += copies 1 + 2 + ... + n bytes. Total copies for n = 100?', '5050', 'n(n+1)/2.', ['100 &times; 101 = 10100.', '/ 2.', eq('5050 bytes')], check=5050)
K.calc('m', 'A profiler samples 100 times a second for 30 s. Samples?', '3000', 'Rate times time.', ['100 &times; 30.', 'Default CPU profile rate is 100 Hz.', eq('3000 samples')], check=3000)
K.calc('h', 'A function has 600 of 3000 CPU samples. Percent of CPU time?', '20', '600 / 3000.', ['0.2.', '&times; 100.', eq('20%')], check=20)
K.calc('h', 'You build for linux/amd64, linux/arm64, darwin/arm64 and windows/amd64. How many binaries from one machine?', '4', 'Cross compile.', ['GOOS and GOARCH pairs.', 'No extra compilers needed.', eq('4 binaries')], check=4)

K.must('Format and vet', 'gofmt -l . and gofmt -w, go vet ./... (printf, copylocks, lostcancel, unreachable).')
K.must('Modernise', 'go fix -diff ./..., then go fix ./... (Go 1.26 modernizers). go mod tidy.')
K.must('Profile', 'go test -bench . -cpuprofile cpu.out, go tool pprof -top cpu.out, -http=:8080 for a flame graph, net/http/pprof in servers.')
K.must('Security and lint', 'govulncheck ./..., golangci-lint run, staticcheck. Pin with go get -tool (Go 1.24).')
K.must('Debug and build', 'dlv debug, break, continue, print. GOOS=linux GOARCH=arm64 go build.')

T = K.topic(
    slug='go-tools', topic='go-tools', step=(3, 'Tools', 'go-s3', 'Vet, fix, lint, profile, scan and debug.', 'Advanced'),
    title='The Go toolbox: vet, fix, pprof and more', short='Go tools', badge='3.1', minutes=45,
    lead='Use the tools that come with Go and the ones every team adds: gofmt, go vet, go fix modernizers, pprof profiles, the race detector, govulncheck, golangci-lint and the Delve debugger.',
    desc='Go tools gofmt go vet printf copylocks lostcancel, go fix modernizers Go 1.26, pprof cpuprofile go tool pprof top flame graph PGO, govulncheck, golangci-lint, staticcheck, tool directive Go 1.24, Delve dlv debugger, CI pipeline',
    summary='Format, vet, modernise, profile, scan and debug Go code.',
    keywords=['go vet', 'go fix', 'pprof', 'govulncheck', 'Delve'],
    recap='<p>Format and vet always, lint and race test in CI, profile before optimising, and scan dependencies with govulncheck.</p>',
    added='2026-12-03')
