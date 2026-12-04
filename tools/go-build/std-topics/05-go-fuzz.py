# Standard library 2.2: fuzzing. Checked against the Go fuzzing documentation (go.dev/doc/security/fuzz: native
# fuzzing since Go 1.18, FuzzXxx(f *testing.F), f.Add seed corpus, f.Fuzz target, the supported argument types,
# failing inputs written to testdata/fuzz/FuzzXxx, only one target per -fuzz run, -fuzztime) and the official
# tutorial "Getting started with fuzzing" whose Reverse example is used here. The fuzz runs are real go test runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-fuzz')
K = Kit()

MOD = """
module example.com/text

go 1.27
"""

REV_BYTES = """
package text

func Reverse(s string) string {
	b := []byte(s)
	for i, j := 0, len(b)-1; i < j; i, j = i+1, j-1 {
		b[i], b[j] = b[j], b[i]
	}
	return string(b)
}
"""

FUZZ_TEST = """
package text

import (
	"testing"
	"unicode/utf8"
)

func FuzzReverse(f *testing.F) {
	for _, seed := range []string{"Hello", " ", "!12345"} {
		f.Add(seed)
	}
	f.Fuzz(func(t *testing.T, orig string) {
		rev := Reverse(orig)
		back := Reverse(rev)
		if orig != back {
			t.Errorf("before: %q, after: %q", orig, back)
		}
		if utf8.ValidString(orig) && !utf8.ValidString(rev) {
			t.Errorf("Reverse produced invalid UTF-8 %q", rev)
		}
	})
}
"""

K.lesson('why', 'What fuzzing is', f'''
{talk('When you test by hand, you only try the inputs you can think of. Real users and attackers send things you never imagined: emojis, empty text, giant numbers, broken bytes. Fuzzing lets the computer invent inputs for you, millions of them, and it watches which ones reach new parts of your code so it can explore smarter. It is like a toddler pressing every button on a TV remote in every order: they will find the combination that crashes it. Go has had fuzzing built into go test since Go 1.18.')}
{viz('gofuzz')}
{table(['Part', 'What it does'], [
    ['<code>func FuzzXxx(f *testing.F)</code>', 'A fuzz test, in a _test.go file'],
    ['<code>f.Add(...)</code>', 'Seed inputs: good starting examples'],
    ['<code>f.Fuzz(func(t *testing.T, ...))</code>', 'The target, called with each generated input'],
    ['<code>go test</code>', 'Runs only the seeds, like a normal test'],
    ['<code>go test -fuzz=FuzzXxx</code>', 'Generates new inputs until it fails or you stop it'],
    ['<code>testdata/fuzz/FuzzXxx/</code>', 'Where a failing input is saved, so it becomes a regression test']])}
''', kw=['fuzzing', 'fuzz test', 'testing.F', 'corpus', 'Go 1.18'])

K.lesson('find', 'Fuzzing finds a real bug', f'''
{talk('Here is the example from the official Go tutorial. Reverse flips a string by flipping its bytes. With plain English words it works, so a normal test passes. But some characters, like the Hindi letter or an emoji, take more than one byte in UTF 8. Flipping the bytes scrambles them into invalid text. We do not tell the fuzzer about this. We only state two properties that must always be true: reversing twice gives back the original, and valid text stays valid. The fuzzer then hunts for an input that breaks a property.')}
{gomodule('seeds', {'go.mod': MOD, 'reverse.go': REV_BYTES, 'reverse_test.go': FUZZ_TEST}, cmd=(('go', 'test', '-v', '.'),), notes={
    'reverse.go': {4: 'Works on bytes. This is the hidden bug.'},
    'reverse_test.go': {9: 'A fuzz test starts with Fuzz and takes *testing.F.',
                        11: 'Seeds: normal starting inputs.',
                        13: 'The target gets one generated string each call.',
                        16: 'Property 1: reversing twice gives the original.',
                        19: 'Property 2: valid UTF-8 must stay valid.'}},
    title='Step 1: plain go test runs only the seeds, and passes')}
{gomodule('fuzzrun', {'go.mod': MOD, 'reverse.go': REV_BYTES, 'reverse_test.go': FUZZ_TEST},
    cmd=(('go', 'test', '-fuzz=FuzzReverse', '-fuzztime=30s', '.'),), want_error=True,
    title='Step 2: go test -fuzz generates inputs and finds a failure')}
{note('The failing input is written under <code>testdata/fuzz/FuzzReverse/</code>. Commit that file: from then on, plain <code>go test</code> replays it every time, so the bug can never come back silently.', 'tip')}
''', kw=['go test -fuzz', 'f.Add', 'f.Fuzz', 'properties', 'UTF-8 bug', 'Reverse'])

K.lesson('fix', 'Fixing the bug and fuzzing again', f'''
{talk('The fix is to reverse runes, which are whole characters, instead of bytes. One more surprise remains: if the input is not valid UTF 8 at all, converting to runes replaces bad bytes, so reversing twice cannot give back the original. The tutorial handles this by returning an error for invalid input, and the fuzz target skips those cases. After the fix, the fuzzer runs for the full time and finds nothing.')}
{gomodule('fixed', {'go.mod': MOD, 'reverse.go': """
package text

import (
	"errors"
	"unicode/utf8"
)

func Reverse(s string) (string, error) {
	if !utf8.ValidString(s) {
		return s, errors.New("input is not valid UTF-8")
	}
	r := []rune(s)
	for i, j := 0, len(r)-1; i < j; i, j = i+1, j-1 {
		r[i], r[j] = r[j], r[i]
	}
	return string(r), nil
}
""", 'reverse_test.go': """
package text

import (
	"testing"
	"unicode/utf8"
)

func FuzzReverse(f *testing.F) {
	for _, seed := range []string{"Hello", " ", "!12345", "नमस्ते"} {
		f.Add(seed)
	}
	f.Fuzz(func(t *testing.T, orig string) {
		rev, err := Reverse(orig)
		if err != nil {
			return
		}
		back, _ := Reverse(rev)
		if orig != back {
			t.Errorf("before: %q, after: %q", orig, back)
		}
		if !utf8.ValidString(rev) {
			t.Errorf("Reverse produced invalid UTF-8 %q", rev)
		}
	})
}
"""}, cmd=(('go', 'test', '-fuzz=FuzzReverse', '-fuzztime=5s', '.'),), notes={
    'reverse.go': {9: 'Reject input that is not valid text.',
                   12: 'Runes are whole characters, so they reverse safely.'},
    'reverse_test.go': {9: 'A Hindi word is a good seed: many bytes per character.',
                        14: 'Skip inputs the function rightly refuses.'}},
    title='After the fix, 5 seconds of fuzzing find nothing')}
{steps('Good properties to fuzz', ['Round trip: decode(encode(x)) equals x.', 'No panic for any input to a parser.', 'Two implementations agree, such as a fast one and a simple one.', 'Output stays inside limits, such as valid UTF-8 or a length bound.', 'Sorting gives a sorted result with the same items.'])}
''', kw=['fix', 'runes', 'invalid UTF-8', 'fuzz properties', 'round trip'])

K.lesson('more', 'Types, limits and where fuzzing shines', f'''
{talk('Fuzz targets accept simple types only: string, byte slices, every int and uint size, float32 and float64, bool, rune and byte. You can fuzz only one target per run, so CI usually runs plain go test for the seeds on every push and a longer fuzz job at night. Fuzzing is most useful for code that reads input from the outside world: parsers, decoders, file formats and network protocols. The Go project fuzzes its own standard library, and fuzzing has found many real bugs and security issues in parsers.')}
{table(['Fuzz this', 'Because'], [
    ['JSON, CSV, YAML and config parsers', 'They read untrusted text'],
    ['Image and file decoders', 'Crafted files can crash programs'],
    ['URL, path and query handling', 'Strange characters cause security bugs'],
    ['Compression and encoding', 'Round trips are easy properties'],
    ['Maths with limits', 'Overflow at the edges']])}
{sh(['$ go test ./...                                  # seeds only, fast, every push',
     '$ go test -fuzz=FuzzReverse -fuzztime=10m ./text   # nightly job',
     '$ go test -run=FuzzReverse/e88481cca056c4be         # replay one saved failure',
     '$ go clean -fuzzcache                             # drop the generated corpus'], 'Fuzzing in a project')}
''', kw=['fuzz types', 'fuzztime', 'CI', 'parsers', 'security'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Know what fuzzing is and run go test -fuzz on a ready made test.</p>',
        '<p>Write FuzzXxx with seeds and simple properties. Commit failures in testdata.</p>',
        '<p>Choose strong properties (round trips, two implementations agree), fuzz parsers in CI at night.</p>',
        '<p>Fuzz structured input by decoding bytes into structs, measure coverage, join OSS-Fuzz style continuous fuzzing.</p>')}
{grow('Run a fuzzer.', 'Write fuzz properties.', 'Fuzz everything that reads input.')}
{task('runes', 'e', 'Reverse by runes', '<p>Make <code>Reverse</code> work on runes so the output is <code>etsamaN olleH</code> and the Hindi word reverses into valid text, printing <code>true</code>.</p>', """
package main

import (
	"fmt"
	"unicode/utf8"
)

func Reverse(s string) string {
	b := []byte(s)
	for i, j := 0, len(b)-1; i < j; i, j = i+1, j-1 {
		b[i], b[j] = b[j], b[i]
	}
	return string(b)
}

func main() {
	fmt.Println(Reverse("Hello Namaste"))
	fmt.Println(utf8.ValidString(Reverse("नमस्ते")))
}
""", """
package main

import (
	"fmt"
	"unicode/utf8"
)

func Reverse(s string) string {
	r := []rune(s)
	for i, j := 0, len(r)-1; i < j; i, j = i+1, j-1 {
		r[i], r[j] = r[j], r[i]
	}
	return string(r)
}

func main() {
	fmt.Println(Reverse("Hello Namaste"))
	fmt.Println(utf8.ValidString(Reverse("नमस्ते")))
}
""", 'etsamaN olleH\ntrue\n', 'Change []byte to []rune in Reverse.')}
''', kw=['beginner', 'expert', 'reverse runes'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Fuzzing</b> generates inputs guided by coverage, built into go test since Go 1.18.',
    '<b>FuzzXxx(f *testing.F)</b> with f.Add seeds and f.Fuzz(func(t *testing.T, ...)).',
    '<b>Properties</b> such as round trips and no panics replace fixed expected values.',
    '<b>Failures</b> are saved in testdata/fuzz and replayed by every go test.',
    '<b>Fuzz</b> parsers and decoders, one target per run, longer runs at night.'],
    'Standard library 3.1: the Go tools.')}
''', kw=['summary'])

K.quiz('e', 'What does a fuzzer do?', ['Formats code', 'Generates many inputs to find failures', 'Measures speed', 'Checks races'], 1, 'Generated inputs.', 'Guided by coverage.')
K.quiz('e', 'A fuzz test name starts with?', ['Test', 'Fuzz', 'Bench', 'Example'], 1, 'Fuzz.', 'func FuzzXxx(f *testing.F).')
K.quiz('e', 'Which Go version added native fuzzing?', ['1.11', '1.18', '1.21', '1.24'], 1, '1.18.', 'Along with generics.')
K.quiz('e', 'How do you give starting inputs?', ['f.Seed', 'f.Add', 'f.Input', 't.Add'], 1, 'Add.', 'The seed corpus.')
K.quiz('m', 'What does plain go test do with a fuzz test?', ['Skips it', 'Runs only the seeds and saved failures', 'Fuzzes forever', 'Fails'], 1, 'Seeds.', 'Use -fuzz to generate.')
K.quiz('m', 'Where is a failing input saved?', ['/tmp', 'testdata/fuzz/FuzzXxx/', 'go.sum', 'Nowhere'], 1, 'testdata.', 'Commit it.')
K.quiz('m', 'Why did byte Reverse fail?', ['Slow', 'Multi byte UTF-8 characters were split and scrambled', 'Empty strings', 'Overflow'], 1, 'UTF-8.', 'Reverse runes instead.')
K.quiz('m', 'Which type can a fuzz target NOT take directly?', ['string', '[]byte', 'map[string]int', 'int64'], 2, 'Simple types only.', 'Decode bytes into structs yourself.')
K.quiz('h', 'A good fuzz property for a JSON encoder?', ['Output is short', 'Unmarshal(Marshal(x)) equals x', 'It is fast', 'It prints'], 1, 'Round trip.', 'Easy and strong.')
K.quiz('h', 'How many fuzz targets per -fuzz run?', ['All', 'One', 'Two', 'Ten'], 1, 'One.', 'Run separate jobs for more.')
K.quiz('x', 'Interview: what is the difference between fuzzing and table tests?', ['None', 'Tables check chosen inputs and outputs, fuzzing checks properties over generated inputs', 'Fuzzing is slower only', 'Tables are random'], 1, 'Both are useful.', 'Use both.')

K.calc('e', 'The seed list has 3 strings. How many seed runs does plain go test do?', '3', 'One per seed.', ['Hello, space, !12345.', 'No saved failures yet.', eq('3')], check=3)
K.calc('e', '"नमस्ते" has 6 runes of 3 bytes each. Byte length?', '18', '6 times 3.', ['Devanagari letters are 3 bytes in UTF-8.', '6 &times; 3.', eq('18 bytes')], check=18)
K.calc('m', 'A fuzzer runs 50,000 inputs a second for 30 s. Inputs tried?', '1500000', 'Rate times time.', ['50,000 &times; 30.', 'One and a half million.', eq('1,500,000')], check=1500000)
K.calc('m', '"Hello Namaste" has how many runes?', '13', 'Count letters and the space.', ['Hello is 5.', 'One space.', 'Namaste is 7.', eq('5 + 1 + 7 = 13')], check=13)
K.calc('h', 'A bug needs one specific byte at one specific spot in a 1 byte input. Random tries to hit it, on average?', '256', 'One in 256.', ['A byte has 256 values.', 'Expected tries is 1 / p.', eq('256')], check=256)
K.calc('h', 'A nightly job fuzzes 4 targets for 15 min each. Total minutes?', '60', 'One target per run.', ['Runs are separate.', '4 &times; 15.', eq('60 minutes')], check=60)

K.must('Shape', 'func FuzzX(f *testing.F) with f.Add(seed) for seeds, then f.Fuzz(func(t *testing.T, s string) { ... }).')
K.must('Run', 'go test (seeds only), go test -fuzz=FuzzX -fuzztime=30s, one target per run.')
K.must('Properties', 'Round trip, no panic, two implementations agree, output stays valid.')
K.must('Corpus', 'Failures saved in testdata/fuzz/FuzzX/. Commit them. go clean -fuzzcache.')
K.must('Types', 'string, []byte, int and uint sizes, float32, float64, bool, rune, byte.')

T = K.topic(
    slug='go-fuzz', topic='go-fuzz', step=(2, 'Testing', 'go-s2', 'Unit tests, tables, benchmarks and fuzzing.', 'Intermediate'),
    title='Fuzzing: let Go find the bugs', short='Fuzzing', badge='2.2', minutes=35,
    lead='Write fuzz tests with testing.F, give seeds, state properties that must always hold, and watch go test -fuzz find a real UTF-8 bug that hand written tests missed.',
    desc='Go native fuzzing since Go 1.18, FuzzXxx testing.F, f.Add seed corpus, f.Fuzz target, go test -fuzz -fuzztime, testdata/fuzz, properties round trip, Reverse UTF-8 runes example from the official tutorial',
    summary='Native Go fuzzing: seeds, properties, finding and fixing a real bug.',
    keywords=['fuzzing', 'go test -fuzz', 'testing.F', 'corpus', 'properties'],
    recap='<p>A fuzz test states properties, and Go generates inputs until one breaks. Saved failures become regression tests.</p>',
    added='2026-12-03')
