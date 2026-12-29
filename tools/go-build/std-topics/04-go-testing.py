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
<h3>The scales at the market</h3>
<p>Once a year an inspector goes across the market with a small case. In it there are weights, exactly 1 kilo, exactly 500 grams. He puts one on the scales of the cheese stall and looks. Does it say 1,000? Then there is a sticker on it. He does not take the scales apart. He puts in something of which he knows what has to come out.</p>
<p>A test is precisely this. A small program that calls your program with something for which you know the answer. Add 2 and 2, it has to be 4. If something else comes out, it reports it.</p>
<p>In Go this is built in. A file whose name ends in <code>_test.go</code>. In it there are functions that begin with <code>Test</code>. The command <code>go test</code>. No library, no settings.</p>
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
<h3>Reading the first test</h3>
<p><code>TestAdd</code> calls <code>Add(2, 2)</code> and calls the result <code>got</code>. If it is not 4, it writes a message. Look at how it is written: <code>Add(2, 2) = %d, want 4</code>. What was called, what came, what was expected. In a year somebody will read this who has never seen the code. They should not have to open the file.</p>
<p>There is no <code>assert</code>. For people from other languages this is unusual. In Go a test is ordinary code with an ordinary <code>if</code>. If it is quiet, all is well.</p>
<p><code>Errorf</code> reports and goes on. <code>Fatalf</code> reports and stops this test. Take Fatalf if everything after it makes no sense any longer, when the file could not even be opened for instance. Otherwise Errorf, so that you see everything that is wrong at once and not only the first.</p>
<p>In the output it says for each <code>--- PASS</code> and at the end <code>ok</code> with the time, 3 thousandths of a second. This is important. Tests that take half an hour are not run by anybody.</p>
{table(['Command', 'Does'], [
    ['<code>go test ./...</code>', 'Test every package in the module'],
    ['<code>go test -v</code>', 'Show each test name and result'],
    ['<code>go test -run Abs</code>', 'Only tests whose name matches the pattern'],
    ['<code>go test -count=1</code>', 'Ignore the cached result and run again'],
    ['<code>go test -cover</code>', 'Show how much code the tests touched'],
    ['<code>go test -race</code>', 'Run with the data race detector']])}
<h3>What a test is good for if everything works</h3>
<p>People like to say, &ldquo;It works, I tried it out.&rdquo; And that is true, today. The test is for the day in half a year on which somebody changes <code>Abs</code> because it should also be able to do something else. Then nobody tries it out again with all the old cases. The test does. Each time, without getting bored.</p>
<h3>The three steps that every test has</h3>
<p>Look closely, and you will find the same thing in each one. Prepare: what has to be there? Do: one single call. Check: is it what I expected? With Add the preparation is missing, as nothing is needed. With a shopping basket one first has to put something in.</p>
<p>If in a test the &ldquo;do&rdquo; occurs three times, then it is three tests. If the preparation takes up 40 lines, then the function that you are testing is too closely tied to everything else. The test is not the problem here. It is the first one that has noticed it.</p>
<p>And a test must not depend on another one. Go may run them in any order, <code>go test -shuffle=on</code> does this on purpose. If one only works because another has left something behind, then you have two people who cannot leave the house without each other.</p>
''', kw=['go test', '_test.go', 'testing.T', 't.Errorf', 't.Fatalf'])

K.lesson('table', 'Table driven tests and subtests', f'''
<h3>The checklist on the clipboard</h3>
<p>A caretaker checks 40 fire extinguishers. He does not write a separate letter for each one. He has a list. Room, last check, pressure, in order yes or no. He goes along, and behind each there is a tick. If one is not right, he writes it down and goes on to the next. He does not stop after the first bad one and go home.</p>
{viz('gotable')}
<h3>Rows and one loop</h3>
<p>In the animation there are four rows, positive, zero, negative and big. The function that is being tested has forgotten the negative ones. Go goes through all of them. The first two are green, the two others red. And you see at once what they have in common.</p>
<p>If there were only the first row, everything would be green, and the bug would be off to the customer. Then choose the version that is off by one, and then the right one. Add a row of your own, <code>minus one -1 1</code>.</p>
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
<h3>What the report says</h3>
<p><code>calc_test.go:19: Abs(-3) = 2, want 3</code>. And: <code>Abs(-1000) = 999, want 1000</code>. Two messages, and you have the answer without looking at the code. It is always one too few. So somewhere there is a &ldquo;minus one&rdquo; too many.</p>
<p>Each row has a name, and it appears in the report: <code>TestAbs/negative</code>. This is what <code>t.Run</code> does. Give them names that say what is special. &ldquo;case 3&rdquo; helps nobody.</p>
<h3>Which rows belong in it</h3>
<p>Think of the edges. Zero. One. Minus one. Empty. Exactly the limit, one below it and one above. A very large one. Something with an umlaut. Mistakes do not sit in the middle of the field, they sit at the fence. If from 18 on something is allowed, then 17, 18 and 19 belong in it, and 35 can stay out.</p>
<p>And whenever a mistake is found in real life, it becomes a row. First the row, then you see it go red, then you repair it, and then it is green. After a year your table is a diary of everything that ever went wrong. None of it will come back.</p>
{note('Run one row with <code>go test -run TestAbs/negative</code>. The part after the slash matches the subtest name.', 'tip')}
<h3>Comparing larger things</h3>
<p>For numbers and texts there is <code>!=</code>. For slices there is <code>slices.Equal</code>, for maps <code>maps.Equal</code>. For large structs with structs in them people often take the package <code>go-cmp</code>. It says not only that two things are different but also where. &ldquo;Items[2].Price: got 45, want 54.&rdquo; With 40 fields this is worth a great deal.</p>
<p>With errors, do not compare the text. Give your table a column <code>wantErr</code> with the named error and check it with <code>errors.Is</code>. You know why from the chapter on errors. The text gets improved at some time, and then 20 tests are red, although nothing is broken.</p>
''', kw=['table driven tests', 't.Run', 'subtests', 'test cases'])

K.lesson('helpers', 'Helpers, cleanup and test tools', f'''
<h3>The camping kitchen</h3>
<p>Whoever cooks on a camping trip has a box. Matches, a pan, a cloth for wiping up at the end. Without the box one could cook as well, only that one would be running around looking for things every evening, and the meadow would look like it does after a festival.</p>
<p>Go gives you such a box for tests.</p>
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
<h3>What is in the box</h3>
<p><code>t.TempDir()</code> is a fresh folder for this one test. When it is over, the folder is gone. Two tests can never get into each other&rsquo;s way.</p>
<p><code>t.Cleanup</code> is &ldquo;clear this away at the end&rdquo;, no matter whether the test went well. Similar to defer, but it also works from a helper function. In the output one sees it: &ldquo;cleanup runs after the test&rdquo;.</p>
<p><code>t.Helper()</code> is for the reports. If <code>checkBody</code> is called from ten places and one goes wrong, then you want to know from which place, and not that it is in line 14 of the helper. This one line makes sure of it.</p>
<p><code>httptest</code> puts up a stage for web handlers. A request made of cardboard, and a recorder that writes down what the handler answers. Nothing goes over the network. <code>/</code> has to give &ldquo;Hello, Gopher!&rdquo;, and <code>/?name=Asha</code> &ldquo;Hello, Asha!&rdquo;.</p>
<p><code>t.Parallel()</code> says, &ldquo;This one may run beside others.&rdquo; In the output there is a <code>PAUSE</code> and later a <code>CONT</code>. The test steps aside, lets the others go first, and then the parallel ones run together.</p>
<h3>100 percent of what</h3>
<p>At the end it says <code>coverage: 100.0%</code>. Every line was carried out at least once. This is nice and says less than one thinks. A line that was carried out has not been checked. One can write a test that calls everything and compares nothing. It has 100 percent and finds no mistake at all. Use the number the other way round. Where it is 0, nobody has ever looked.</p>
<h3>A stand in for the outside world</h3>
<p>Your function sends an email. The test must not do this. So your function takes something that has a <code>Send</code> method, an interface. In the real program it is the mail server. In the test it is a small struct that only writes down what was sent.</p>
<p>After this the test can ask, &ldquo;Was one sent? To whom? Did her name stand in it?&rdquo; And it can do something that would be hard with a real server: refuse. &ldquo;The mail server says no.&rdquo; What does your program do then? In real life this happens once a month at night. In the test it happens now, in a thousandth of a second, as often as you like.</p>
<p>You do not need a library for this. Five lines, a struct with a slice in it. In Go most people write this by hand, and anybody can read it.</p>
''', kw=['t.Helper', 't.Cleanup', 't.TempDir', 't.Parallel', 't.Context', 'httptest', 'coverage'])

K.lesson('bench', 'Benchmarks and examples', f'''
<h3>Two routes to work</h3>
<p>Two colleagues argue about which route is quicker. They argue for weeks. Then one of them drives each route twenty times and writes it down. After this nobody argues any more.</p>
<p>A benchmark drives the route often enough that one gets a reliable number.</p>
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
<h3>Reading the four numbers</h3>
<p><code>BenchmarkJoinPlus-4 20000 293.1 ns/op 232 B/op 9 allocs/op</code>. The 4 is the number of cores. It was run 20,000 times. Each time took 293 billionths of a second. Each time 232 bytes were fetched from the store, in 9 trips.</p>
<p>The builder: 127 nanoseconds, 120 bytes, 4 trips. So a bit more than twice as fast with ten words. You know the reason from the chapter on strings. With plus everything is copied out again for each word.</p>
<p>The trips to the store are often the more interesting number. Each one has to be cleared away later by the garbage collector. If you do not know why something is slow, look at the last column first.</p>
<h3>Does it matter at all</h3>
<p>166 nanoseconds are saved. If this is called 100 times a day, then in a hundred years you have saved less than one second. If it is called 10 million times per second, it is what decides. So before you make anything faster: how often does it happen?</p>
<h3>The example that is also a test</h3>
<p><code>ExampleJoinBuilder</code> prints something, and below it there is a comment <code>// Output: Gopher</code>. Go carries it out and compares. And at the same time it appears in the documentation of the package. So the example in the instructions can never be out of date, because otherwise the test is red. Everybody who has ever copied an example from the internet that did not work knows what this is worth.</p>
{note('Benchmark numbers depend on the machine and on what else is running. Compare two versions on the same machine, run several times with <code>-count=10</code>, and use the benchstat tool to see if a change is real.', 'warn')}
<h3>Making sure that it is not chance</h3>
<p>A single run says little. On the computer something else is running, it gets warm, and it slows down. Say that the first run says 293 and the second 310. Did you make it worse, or did an update start?</p>
<p>Do it ten times, <code>-count=10</code>, and save it in a file. Then change the code, ten more, into a second file. The tool <code>benchstat</code> puts both side by side and says, for example, &ldquo;-56%, p=0.000&rdquo;. The p is the important thing. It says how likely it is that it was only chance. If it says &ldquo;~&rdquo;, then there is no difference that one could trust, even if one number is a little smaller. Many celebrated improvements disappear at this point. It is better if this happens at your desk than in a meeting.</p>
''', kw=['benchmark', 'b.Loop', 'benchmem', 'allocations', 'Example tests', 'strings.Builder'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<h3>What not to test</h3>
<p>One can also overdo it. Whether Go can add up has been tested by others. A function that only passes on a value does not need a test of its own. If you test every small inner function separately, then each time you tidy up you have to rewrite 30 tests although nothing has changed on the outside.</p>
<p>Test what somebody from outside notices. The answer to a request, the content of the file, the total on the invoice. If you can throw away the inside completely and write it anew and the tests stay green, then they are at the right place. A good question to end with is this: if this test went red, would anybody have to be told? If not, it can go.</p>
{ladder('<p>Write TestXxx functions, run go test, read failures.</p>',
        '<p>Table driven tests with t.Run, helpers, TempDir, httptest, coverage.</p>',
        '<p>Benchmarks with b.Loop and -benchmem, examples, parallel tests, the race detector in CI.</p>',
        '<p>Fuzzing, testing/synctest for time and concurrency, golden files, integration tests with containers, coverage of whole programs with go build -cover.</p>')}
{grow('Check one case.', 'Check a whole table.', 'Measure and harden code.')}
<h3>Planning the rows for a real function</h3>
<p>A function calculates the postage. Up to 1 kilo it costs 5, up to 5 kilos 9, up to 20 kilos 17, above this it is an error. Which rows do you need?</p>
<p>At the fences: 1.0 gives 5, 1.01 gives 9. 5.0 gives 9, 5.01 gives 17. 20.0 gives 17, 20.01 gives an error. Then 0 and a negative number: errors, or is an empty parcel allowed? You do not know. This is the most valuable moment when testing. You notice that nobody has decided it. Ask.</p>
<p>Eight rows, ten minutes. If somebody later writes <code>&lt;</code> instead of <code>&lt;=</code>, three of them turn red at once, and the names say which fence it is.</p>
<h3>A second example: the theatre fire inspection in Riga</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small theatre in Riga Ilze Kalniņa is responsible for the evening running smoothly. Before each performance she goes through the house. In the beginning she did it from memory. &ldquo;I know this house.&rdquo; On one evening the emergency light on the left staircase did not work. She had looked at the right one, and thought, &ldquo;The left one will be the same.&rdquo;</p>
<p>Now she has a board with 23 lines. For each one there is what she does and what has to happen. &ldquo;Press the red button in the cellar. Lamp 4 must light up.&rdquo; She does not write, &ldquo;Check lamp.&rdquo; When her deputy did it, there were simply 23 ticks. &ldquo;What did you do with number 9?&rdquo; &ldquo;Looked at it.&rdquo; &ldquo;And did it light up?&rdquo; &ldquo;Was it supposed to?&rdquo;</p>
<p>If something does not work, she notes it down and goes on to line 23. Her predecessor had gone back to the office with each fault, and so on some evenings he only found out ten minutes before the performance that there was a second one.</p>
<p>One day a lamp falls down at the edge of the stage. Nobody is hurt. The next morning there is a line 24, &ldquo;Shake lamp bracket at the front right&rdquo;. She shakes it before it has been repaired. It wobbles. Good, so the line finds what it is supposed to find. Then it is repaired. Then she shakes it again. &ldquo;Why did you shake it when you knew that it was loose?&rdquo; asks the technician. &ldquo;So that I know that my shaking is worth something,&rdquo; she says.</p>
<p>For the rehearsal of a storm scene the technicians want to use real water. She says no. They take a hose with rice in it, which sounds the same, and the stage stays dry. When all is finished, the rice is swept up. This stands at the bottom of the board, no matter how the rehearsal went.</p>
<p>The director asks whether one could shorten the round. It takes 40 minutes. She stops the time for each line for a week. Everybody had thought it was the stairs. It is the key. For seven doors she goes back to the porter each time to fetch the next one. Now they are on a ring. 22 minutes.</p>
<p>A visitor from the authorities looks at the board with its 24 ticks. &ldquo;So everything is in order in your house.&rdquo; &ldquo;No,&rdquo; says Ilze. &ldquo;So everything is in order that I have thought of.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;First I write the program, and at the end, if there is time, the tests.&rdquo; There is never any time at the end. And something else goes missing. Whoever writes the test early notices that a function can hardly be tested, because it reads the clock, opens the database and prints something, all at once. This is a sign that it is doing too much. Tests written afterwards describe what the code does. Tests written early describe what it is supposed to do. When the two are different, one would like to know.</p>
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
<p>Think of a machine in your home, the coffee machine or the lift. Write five rows for it: what do I do, and what has to happen? At least two of them have to be at the fence. Fill in no water at all. Press two buttons at the same time.</p>
<p>Then answer: when do you take Errorf and when Fatalf? And what does 100 percent coverage not tell you?</p>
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
