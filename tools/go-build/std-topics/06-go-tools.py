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
{talk('A carpenter does not only own a hammer. They have a measuring tape, a level and sandpaper. Go ships with its own toolbox in the go command, and a few famous extra tools sit next to it. gofmt makes every file look the same, so code reviews are about logic and not spaces. go vet finds suspicious code that compiles but is probably wrong. The race detector finds data races. govulncheck tells you if your program calls code with a known security hole. pprof shows where time and memory go. Pick the mistakes in the animation and see which tool catches each one.')}
{viz('gotools')}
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
''', kw=['go tools', 'gofmt', 'go vet', 'staticcheck', 'golangci-lint', 'govulncheck', 'Delve'])

K.lesson('vet', 'go vet: code that compiles but is wrong', f'''
{talk('The compiler checks the rules of the language. go vet checks for mistakes that follow the rules but still look like bugs. Below, each line compiles fine, yet go vet complains about four of them: a Printf verb that does not match its value, a struct with a mutex copied by value, a cancel function that is thrown away so the context leaks, and code after a return that can never run. go test runs a small set of vet checks on its own, and most teams run go vet in CI on every push.')}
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
''', kw=['go vet', 'printf check', 'copylocks', 'lostcancel', 'unreachable'])

K.lesson('fmtfix', 'gofmt, go fix and staying modern', f'''
{talk('gofmt rewrites a file into the one official layout: tabs for indents, spaces in the right places, imports sorted. Editors run it every time you save, so in Go nobody argues about style. go fix goes further. In Go 1.26 it was rebuilt with modernizers that update old patterns to newer Go: interface curly braces becomes any, a counting loop becomes range over an int, a hand written clamp becomes min, and splitting into a slice only to loop over it becomes strings dot SplitSeq. Run it with minus diff first to see what it would change.')}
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
{sh(['$ gofmt -l .          # list files that are not formatted',
     '$ gofmt -w main.go    # rewrite a file in place',
     '$ go fix ./...        # apply the modernizers',
     '$ go mod tidy         # add missing and remove unused modules'], 'Keeping code tidy')}
''', kw=['gofmt', 'go fix', 'modernizers', 'Go 1.26', 'go mod tidy'])

K.lesson('pprof', 'Profiling with pprof', f'''
{talk('When a program is slow, guessing is a trap. A profiler watches the program and counts where the time goes, about a hundred times a second. Go has one built in. Add minus cpuprofile to a benchmark, or import net slash http slash pprof in a server, then read the result with go tool pprof. The top view lists the functions that used the most CPU. Here, building a string with plus equals in a loop spends its time copying memory again and again.')}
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
{table(['Profile', 'How to get it', 'Answers'], [
    ['CPU', '<code>-cpuprofile</code> or <code>/debug/pprof/profile</code>', 'Where is the time spent'],
    ['Heap', '<code>-memprofile</code> or <code>/debug/pprof/heap</code>', 'Who allocates memory'],
    ['Goroutine', '<code>/debug/pprof/goroutine</code>', 'Which goroutines are stuck and where'],
    ['Block and mutex', '<code>-blockprofile</code>, <code>-mutexprofile</code>', 'Where goroutines wait'],
    ['Trace', '<code>-trace</code> then <code>go tool trace</code>', 'A timeline of scheduling and GC']])}
{note('<code>go tool pprof -http=:8080 cpu.out</code> opens a web view with a flame graph. Since Go 1.21, a CPU profile saved as default.pgo in the main package also lets the compiler optimise the hot paths (profile guided optimisation).', 'tip')}
''', kw=['pprof', 'cpuprofile', 'flame graph', 'profiling', 'PGO'])

K.lesson('more', 'Security scans, linters and the debugger', f'''
{talk('Your code is only part of your program, the rest comes from modules you import. govulncheck compares your dependencies against the Go vulnerability database, and it is clever: it only warns when your code really calls the vulnerable function, so you are not flooded with noise. golangci lint runs many linters together, such as staticcheck, errcheck and gosec, and is the usual choice in CI. Delve, the dlv command, is the Go debugger used under the hood by VS Code and GoLand. And since Go 1.24, a tool directive in go dot mod pins tools like these to exact versions for the whole team.')}
{sh(['$ go install golang.org/x/vuln/cmd/govulncheck@latest',
     '$ govulncheck ./...                  # reports only vulnerable code you really call',
     '$ golangci-lint run ./...            # many linters in one pass',
     '$ go get -tool honnef.co/go/tools/cmd/staticcheck   # Go 1.24 tool directive',
     '$ go tool staticcheck ./...          # runs the pinned version',
     '$ dlv debug . -- --port 8080         # start the debugger',
     '(dlv) break main.go:25',
     '(dlv) continue',
     '(dlv) print total'], 'Scanners, linters and the debugger')}
{steps('A sensible CI pipeline for Go', ['gofmt -l . must print nothing.', 'go vet ./...', 'golangci-lint run (or staticcheck).', 'go test -race -cover ./...', 'govulncheck ./...', 'go build for each target, for example GOOS=linux GOARCH=arm64.'])}
''', kw=['govulncheck', 'golangci-lint', 'staticcheck', 'Delve', 'tool directive', 'CI pipeline'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Format on save, run go vet and go test.</p>',
        '<p>Add golangci-lint and the race detector to CI, read go vet messages, use go doc.</p>',
        '<p>Profile with pprof, fix hot spots, run govulncheck, pin tools with the tool directive.</p>',
        '<p>Write custom analyzers, use PGO, trace scheduler issues with go tool trace, debug production with Delve and core dumps.</p>')}
{grow('Format and vet.', 'Lint and test in CI.', 'Profile, scan and debug deeply.')}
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
