# Standard library 2.1: testing. Checked against the testing package docs (TestXxx(t *testing.T), Errorf versus
# Fatalf, t.Run subtests, t.Helper, t.Cleanup, t.TempDir, t.Parallel, t.Context added in Go 1.24, BenchmarkXxx with
# b.Loop added in Go 1.24, ExampleXxx with an Output comment), the go test flags (-run, -v, -count, -cover,
# -coverprofile, -bench, -benchmem, -race), net/http/httptest, the Go wiki page on table driven tests and the Go 1.25
# release notes (testing/synctest became generally available). Test runs shown are real go test runs with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-testing')
K = Kit()

MOD = """
module example.com/calc

go 1.27
"""

K.lesson('first', 'Your first test', f'''
{talk('A test is a small program that checks your real program, the same way a shop checks a calculator before selling it: press 2 plus 2 and expect 4. In Go, testing is built in. Put tests in a file whose name ends with underscore test dot go, next to the code. Each test is a function whose name starts with Test and takes a pointer to testing dot T. Run go test, and Go finds and runs them all. No extra library is needed.')}
{gomodule('first', {
    'go.mod': MOD,
    'calc.go': """
package calc

func Add(a, b int) int {
	return a + b
}

func Abs(n int) int {
	if n < 0 {
		return -n
	}
	return n
}
""",
    'calc_test.go': """
package calc

import "testing"

func TestAdd(t *testing.T) {
	got := Add(2, 2)
	if got != 4 {
		t.Errorf("Add(2, 2) = %d, want 4", got)
	}
}

func TestAbs(t *testing.T) {
	if got := Abs(-3); got != 3 {
		t.Fatalf("Abs(-3) = %d, want 3", got)
	}
}
"""}, cmd=(('go', 'test', '-v', '.'),), notes={
    'calc_test.go': {1: 'Same package, so tests can see unexported names too.',
                     5: 'Name starts with Test, takes *testing.T.',
                     8: 'Errorf records a failure and keeps going.',
                     14: 'Fatalf records a failure and stops this test at once.'}},
    title='A package with its tests: go test -v')}
{table(['Command', 'Does'], [
    ['<code>go test ./...</code>', 'Test every package in the module'],
    ['<code>go test -v</code>', 'Show each test name and result'],
    ['<code>go test -run Abs</code>', 'Only tests whose name matches the pattern'],
    ['<code>go test -count=1</code>', 'Ignore the cached result and run again'],
    ['<code>go test -cover</code>', 'Show how much code the tests touched'],
    ['<code>go test -race</code>', 'Run with the data race detector']])}
''', kw=['go test', '_test.go', 'testing.T', 't.Errorf', 't.Fatalf'])

K.lesson('table', 'Table driven tests and subtests', f'''
{talk('Real code needs many checks: positive numbers, zero, negative numbers, very big numbers. Instead of copying the same test again and again, Go programmers write a table: a slice of small structs, one row per case, and a single loop that checks each row. t dot Run gives each row its own name, so a failure tells you exactly which case broke. Try the animation: pick a buggy Abs and see which rows go red.')}
{viz('gotable')}
{gomodule('table', {
    'go.mod': MOD,
    'calc.go': """
package calc

func Abs(n int) int {
	if n < 0 {
		return -n - 1
	}
	return n
}
""",
    'calc_test.go': """
package calc

import "testing"

func TestAbs(t *testing.T) {
	tests := []struct {
		name string
		in   int
		want int
	}{
		{"positive", 5, 5},
		{"zero", 0, 0},
		{"negative", -3, 3},
		{"big", -1000, 1000},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			if got := Abs(tt.in); got != tt.want {
				t.Errorf("Abs(%d) = %d, want %d", tt.in, got, tt.want)
			}
		})
	}
}
"""}, cmd=(('go', 'test', '-v', '.'),), want_error=True, notes={
    'calc.go': {5: 'A planted off by one bug for negative numbers.'},
    'calc_test.go': {6: 'An anonymous struct type: one row per case.',
                     11: 'Each row is name, input, expected output.',
                     16: 'One loop checks every row.',
                     17: 't.Run makes a named subtest, TestAbs/negative.',
                     19: 'The message says input, got and want. Very easy to debug.'}},
    title='A table driven test catches the bug (real go test output)')}
{note('Run one row with <code>go test -run TestAbs/negative</code>. The part after the slash matches the subtest name.', 'tip')}
''', kw=['table driven tests', 't.Run', 'subtests', 'test cases'])

K.lesson('helpers', 'Helpers, cleanup and test tools', f'''
{talk('As tests grow, a few tools keep them tidy. t dot Helper marks a function as a helper, so a failure points to the line in the test, not inside the helper. t dot Cleanup registers work to run after the test, like closing a database. t dot TempDir gives a fresh folder that is removed afterwards. t dot Context, added in Go 1.24, gives a context that is cancelled when the test ends. t dot Parallel lets slow independent tests run at the same time. And net slash http slash httptest lets you test web handlers with no real network.')}
{gomodule('helpers', {
    'go.mod': MOD,
    'greet.go': """
package calc

import (
	"fmt"
	"net/http"
	"os"
)

func Hello(w http.ResponseWriter, r *http.Request) {
	name := r.URL.Query().Get("name")
	if name == "" {
		name = "Gopher"
	}
	fmt.Fprintf(w, "Hello, %s!", name)
}

func Save(path, text string) error {
	return os.WriteFile(path, []byte(text), 0o644)
}
""",
    'greet_test.go': """
package calc

import (
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
)

func checkBody(t *testing.T, url, want string) {
	t.Helper()
	rec := httptest.NewRecorder()
	Hello(rec, httptest.NewRequest("GET", url, nil))
	if got := rec.Body.String(); got != want {
		t.Errorf("GET %s = %q, want %q", url, got, want)
	}
}

func TestHello(t *testing.T) {
	t.Parallel()
	checkBody(t, "/", "Hello, Gopher!")
	checkBody(t, "/?name=Asha", "Hello, Asha!")
}

func TestSave(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "note.txt")
	t.Cleanup(func() { t.Log("cleanup runs after the test") })
	if err := Save(path, "hi"); err != nil {
		t.Fatal(err)
	}
	data, _ := os.ReadFile(path)
	if string(data) != "hi" {
		t.Errorf("file has %q", data)
	}
	if t.Context().Err() != nil {
		t.Error("context should still be live")
	}
}
"""}, cmd=(('go', 'test', '-v', '-cover', '.'),), notes={
    'greet_test.go': {11: 'Failures are reported at the caller line.',
                      12: 'A fake ResponseWriter that records the reply.',
                      13: 'Call the handler directly, no network.',
                      20: 'This test may run alongside other parallel tests.',
                      26: 'A fresh folder, deleted after the test.',
                      28: 'Runs after the test finishes.',
                      36: 'Go 1.24: a context tied to the life of the test.'}},
    title='httptest, Helper, TempDir, Cleanup and Context')}
''', kw=['t.Helper', 't.Cleanup', 't.TempDir', 't.Parallel', 't.Context', 'httptest', 'coverage'])

K.lesson('bench', 'Benchmarks and examples', f'''
{talk('A benchmark answers the question of how fast something is. Its name starts with Benchmark and it takes testing dot B. Since Go 1.24, you write the loop as for b dot Loop, and Go runs the body enough times to get a steady number. Run them with go test minus bench. Adding minus benchmem also counts memory allocations, which are often the hidden cost. Example functions are a third kind: they show how to use your code, appear in the documentation, and are checked by go test against an Output comment.')}
{gomodule('bench', {
    'go.mod': MOD,
    'join.go': """
package calc

import "strings"

func JoinPlus(words []string) string {
	s := ""
	for _, w := range words {
		s += w
	}
	return s
}

func JoinBuilder(words []string) string {
	var sb strings.Builder
	for _, w := range words {
		sb.WriteString(w)
	}
	return sb.String()
}
""",
    'join_test.go': """
package calc

import (
	"fmt"
	"testing"
)

var words = []string{"go", "is", "fast", "and", "simple", "to", "learn", "for", "everyone", "today"}

func BenchmarkJoinPlus(b *testing.B) {
	for b.Loop() {
		JoinPlus(words)
	}
}

func BenchmarkJoinBuilder(b *testing.B) {
	for b.Loop() {
		JoinBuilder(words)
	}
}

func ExampleJoinBuilder() {
	fmt.Println(JoinBuilder([]string{"Go", "pher"}))
	// Output: Gopher
}
"""}, cmd=(('go', 'test', '-run', 'Example', '-bench', '.', '-benchmem', '-benchtime', '20000x', '.'),), notes={
    'join_test.go': {10: 'Name starts with Benchmark and takes *testing.B.',
                     11: 'Go 1.24: b.Loop runs the body as many times as needed.',
                     22: 'An example is also a test.',
                     24: 'go test compares what was printed with this comment.'}},
    title='Benchmarks with b.Loop and -benchmem (real numbers from one run)')}
{note('Benchmark numbers depend on the machine and on what else is running. Compare two versions on the same machine, run several times with <code>-count=10</code>, and use the benchstat tool to see if a change is real.', 'warn')}
''', kw=['benchmark', 'b.Loop', 'benchmem', 'allocations', 'Example tests', 'strings.Builder'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Write TestXxx functions, run go test, read failures.</p>',
        '<p>Table driven tests with t.Run, helpers, TempDir, httptest, coverage.</p>',
        '<p>Benchmarks with b.Loop and -benchmem, examples, parallel tests, the race detector in CI.</p>',
        '<p>Fuzzing, testing/synctest for time and concurrency, golden files, integration tests with containers, coverage of whole programs with go build -cover.</p>')}
{grow('Check one case.', 'Check a whole table.', 'Measure and harden code.')}
{task('fizz', 'm', 'Table check by hand', '<p>Run the table through <code>FizzBuzz</code> and print how many rows pass, as <code>passed 4 of 4</code>.</p>', """
package main

import (
	"fmt"
	"strconv"
)

func FizzBuzz(n int) string {
	switch {
	case n%15 == 0:
		return "FizzBuzz"
	case n%3 == 0:
		return "Fizz"
	case n%5 == 0:
		return "Buzz"
	}
	return strconv.Itoa(n)
}

func main() {
	tests := []struct {
		in   int
		want string
	}{{3, "Fizz"}, {5, "Buzz"}, {15, "FizzBuzz"}, {7, "7"}}
	_ = tests
	fmt.Println("passed 0 of 0")
}
""", """
package main

import (
	"fmt"
	"strconv"
)

func FizzBuzz(n int) string {
	switch {
	case n%15 == 0:
		return "FizzBuzz"
	case n%3 == 0:
		return "Fizz"
	case n%5 == 0:
		return "Buzz"
	}
	return strconv.Itoa(n)
}

func main() {
	tests := []struct {
		in   int
		want string
	}{{3, "Fizz"}, {5, "Buzz"}, {15, "FizzBuzz"}, {7, "7"}}
	passed := 0
	for _, tt := range tests {
		if FizzBuzz(tt.in) == tt.want {
			passed++
		}
	}
	fmt.Printf("passed %d of %d\\n", passed, len(tests))
}
""", 'passed 4 of 4\n', 'Loop over the rows, compare FizzBuzz(tt.in) with tt.want, count the matches.')}
''', kw=['beginner', 'expert', 'FizzBuzz table'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Tests</b> live in _test.go files. func TestXxx(t *testing.T). go test ./... runs them.',
    '<b>Errorf</b> keeps going, <b>Fatalf</b> stops the test.',
    '<b>Tables</b> plus t.Run give named subtests. Run one with -run TestAbs/negative.',
    '<b>Helpers</b>: t.Helper, t.Cleanup, t.TempDir, t.Parallel, t.Context (Go 1.24), httptest.',
    '<b>Benchmarks</b> use for b.Loop() (Go 1.24) with -bench and -benchmem. Examples check an Output comment.'],
    'Standard library 2.2: fuzzing.')}
''', kw=['summary'])

K.quiz('e', 'Test files must end with?', ['.test', '_test.go', 'Test.go', '.spec.go'], 1, 'Naming rule.', 'go build ignores them.')
K.quiz('e', 'A test function signature is?', ['func Test()', 'func TestXxx(t *testing.T)', 'func test(t testing.T)', 'func Check(t *T)'], 1, 'Test prefix.', 'Capital letter after Test.')
K.quiz('e', 'Which command runs every test in the module?', ['go run test', 'go test ./...', 'go check', 'go vet'], 1, 'Dot dot dot.', 'All packages below.')
K.quiz('e', 'Difference between t.Errorf and t.Fatalf?', ['None', 'Fatalf stops the test, Errorf continues', 'Errorf stops', 'Fatalf exits all tests'], 1, 'Fatal stops.', 'Use Fatal when later lines cannot run.')
K.quiz('m', 'What does t.Run give you?', ['Speed', 'A named subtest you can run alone', 'Parallel always', 'A benchmark'], 1, 'Subtests.', 'TestAbs/negative.')
K.quiz('m', 'Why call t.Helper() in a helper?', ['Speed', 'So failures point at the calling test line', 'Required', 'To skip it'], 1, 'Line numbers.', 'Better messages.')
K.quiz('m', 'Which flag shows allocations in benchmarks?', ['-cover', '-benchmem', '-race', '-v'], 1, 'Memory.', 'allocs/op and B/op.')
K.quiz('m', 'Which Go 1.24 method is the new benchmark loop?', ['b.N only', 'b.Loop()', 'b.Run()', 'b.Repeat()'], 1, 'Loop.', 'for b.Loop() { ... }')
K.quiz('h', 'How does go test check an Example function?', ['It does not', 'It compares printed output with the // Output: comment', 'By return value', 'By panic'], 1, 'Output comment.', 'No comment means compile only.')
K.quiz('h', 'Why did go test say (cached) and finish at once?', ['Bug', 'Nothing changed since the last pass, so the result was reused', 'Tests skipped', 'Race'], 1, 'Test cache.', '-count=1 forces a run.')
K.quiz('x', 'Interview: how do you test an HTTP handler without starting a server?', ['You cannot', 'httptest.NewRecorder plus httptest.NewRequest, then call the handler', 'Use curl', 'Mock net'], 1, 'httptest.', 'Fast and needs no port.')

K.calc('e', 'A table has 4 rows and the bug breaks only negative numbers. Rows negative and big are negative. How many subtests fail?', '2', 'Count the negatives.', ['-3 and -1000.', 'positive and zero pass.', eq('2 fail')], check=2)
K.calc('e', 'Fizz cases in the task: 3, 5, 15, 7. How many rows print a number?', '1', 'Not divisible by 3 or 5.', ['3 Fizz, 5 Buzz, 15 FizzBuzz.', '7 prints 7.', eq('1')], check=1)
K.calc('m', 'Tests cover 45 of 60 statements. Coverage percent?', '75', '45 / 60.', ['45 / 60 = 0.75.', '&times; 100.', eq('75%')], check=75)
K.calc('m', 'JoinPlus with 10 words makes a new string each step. How many concatenations?', '10', 'One per word.', ['s += w runs 10 times.', 'Each may copy the whole string.', eq('10')], check=10)
K.calc('h', 'A benchmark says 250 ns/op. How many ops fit in one second?', '4000000', '1e9 / 250.', ['1 s = 1,000,000,000 ns.', '/ 250.', eq('4,000,000 ops')], check=4000000)
K.calc('h', '200 tests take 2 s each in series. With t.Parallel and 8 CPUs, ideal time in seconds?', '50', 'Divide by 8.', ['200 &times; 2 = 400 s of work.', '400 / 8.', eq('50 s')], check=50)

K.must('Basics', 'x_test.go, func TestXxx(t *testing.T), go test ./..., -v, -run, -count=1, -cover, -race.')
K.must('Failing', 't.Errorf continue, t.Fatalf stop, t.Log for notes, t.Skip to skip.')
K.must('Tables', 'Slice of structs {name, in, want}, loop, t.Run(tt.name, ...). -run TestX/name.')
K.must('Tools', 't.Helper, t.Cleanup, t.TempDir, t.Parallel, t.Context (1.24), httptest.NewRecorder.')
K.must('Speed', 'func BenchmarkX(b *testing.B) { for b.Loop() { ... } }, -bench . -benchmem. ExampleX with // Output:.')

T = K.topic(
    slug='go-testing', topic='go-testing', step=(2, 'Testing', 'go-s2', 'Unit tests, tables, benchmarks and fuzzing.', 'Intermediate'),
    title='Testing, tables and benchmarks', short='Testing', badge='2.1', minutes=50,
    lead='Write tests with the built in testing package, organise many cases as table driven subtests, use helpers, temp folders and httptest, and measure speed with benchmarks and b.Loop.',
    desc='Go testing package, go test, _test.go, testing.T, Errorf Fatalf, table driven tests t.Run subtests, t.Helper t.Cleanup t.TempDir t.Parallel t.Context, httptest, coverage, benchmarks b.Loop benchmem, Example tests',
    summary='Go tests, table driven subtests, helpers, httptest, benchmarks and examples.',
    keywords=['go test', 'table driven', 't.Run', 'benchmark', 'b.Loop'],
    recap='<p>go test runs TestXxx functions. Tables and t.Run cover many cases, helpers keep tests tidy, and b.Loop measures speed.</p>',
    added='2026-12-03')
