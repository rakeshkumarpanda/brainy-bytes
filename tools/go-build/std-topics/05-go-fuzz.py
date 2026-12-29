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
<h3>The toddler and the remote control</h3>
<p>You buy a new remote control. You try out what you need. On, off, louder, channel 5. Everything works. Then a two year old gets hold of it. They press everything. Two buttons at once, one button forty times, the number 7 with their nose. After ten minutes the television is speaking Finnish, and nobody knows how it happened.</p>
<p>The toddler has found something that you would never have found, because you only did what made sense.</p>
<p>With tests that you write yourself you are always the adult. You try five, zero and minus three. You do not try an empty text with a smiling face behind it, followed by half a character. It would not occur to you. Your users will do it, and a few of them on purpose.</p>
<p>Fuzzing is the toddler. The computer makes up inputs, hundreds of thousands of them, and watches what happens.</p>
{viz('gofuzz')}
<h3>How it gets better at it</h3>
<p>In the animation it begins with &ldquo;hello&rdquo;, which you have given it. This is called a seed. Then it changes something. It turns round, it appends an exclamation mark, it puts something into the middle. With &ldquo;heéllo&rdquo;, 7 bytes long, it finds what it was looking for. The function turns round bytes, and the é consists of two. After turning round, they are the wrong way round, and what comes out is no longer proper text.</p>
<p>It does not simply roll dice. While running, Go watches which parts of your code are reached. If an input opens a door through which none has gone before, it is kept and altered further. So it feels its way deeper and deeper, as somebody would in a dark house who remembers each door that gave way.</p>
<p>Switch over to runes, and the same inputs all pass.</p>
{table(['Part', 'What it does'], [
    ['<code>func FuzzXxx(f *testing.F)</code>', 'A fuzz test, in a _test.go file'],
    ['<code>f.Add(...)</code>', 'Seed inputs: good starting examples'],
    ['<code>f.Fuzz(func(t *testing.T, ...))</code>', 'The target, called with each generated input'],
    ['<code>go test</code>', 'Runs only the seeds, like a normal test'],
    ['<code>go test -fuzz=FuzzXxx</code>', 'Generates new inputs until it fails or you stop it'],
    ['<code>testdata/fuzz/FuzzXxx/</code>', 'Where a failing input is saved, so it becomes a regression test']])}
<h3>The difference from a test</h3>
<p>In a test you say: with this input this has to come out. With a fuzz test you do not know the input. So you cannot say what has to come out either. What can you say then?</p>
<p>You can say what always has to be true. Whoever turns a text round twice gets the old one back. Whoever compresses something and unpacks it has the same as before. A program that reads a file may say, &ldquo;This is rubbish.&rdquo; It may not crash. Such sentences are called properties. Finding them is the real work, and it takes some practice.</p>
<h3>Where the name comes from</h3>
<p>In the autumn of 1988 Barton Miller, a professor in Wisconsin, was sitting at home and was connected to the computer at the university by telephone. Outside there was a thunderstorm. The lightning caused crackling in the line, and strange characters turned up between what he was typing. What amazed him was not the crackling. It was that well known programs crashed because of it. He made a task for his students out of it: feed programs with random characters. They tried it with 90 of the usual tools, and more than a quarter of them fell over.</p>
<p>He called it fuzz, after the noise in the line. Since then somebody has been finding mistakes in this way every year, in programs that everybody uses. What is new in Go is only how easy it is. Before that one needed a tool of its own, a different compiler and a free weekend.</p>
''', kw=['fuzzing', 'fuzz test', 'testing.F', 'corpus', 'Go 1.18'])

K.lesson('find', 'Fuzzing finds a real bug', f'''
<h3>What we claim</h3>
<p><code>Reverse</code> turns a text round. We make two claims about it. If you turn round twice, you have the original again. And if the text was proper UTF-8 beforehand, then it is afterwards too. Nobody can object to either of them.</p>
{gomodule('seeds', {'go.mod': MOD, 'reverse.go': REV_BYTES, 'reverse_test.go': FUZZ_TEST}, cmd=(('go', 'test', '-v', '.'),), notes={
    'reverse.go': {4: 'Works on bytes. This is the hidden bug.'},
    'reverse_test.go': {9: 'A fuzz test starts with Fuzz and takes *testing.F.',
                        11: 'Seeds: normal starting inputs.',
                        13: 'The target gets one generated string each call.',
                        16: 'Property 1: reversing twice gives the original.',
                        19: 'Property 2: valid UTF-8 must stay valid.'}},
    title='Step 1: plain go test runs only the seeds, and passes')}
<h3>Everything is green</h3>
<p>First <code>go test</code> runs quite normally. It takes only the three seeds, &ldquo;Hello&rdquo;, a space and &ldquo;!12345&rdquo;. <code>PASS</code>. If we had stopped here, then we would have been satisfied. Most programs in the world are in precisely this state.</p>
<p>Then we let the toddler at it.</p>
{gomodule('fuzzrun', {'go.mod': MOD, 'reverse.go': REV_BYTES, 'reverse_test.go': FUZZ_TEST},
    cmd=(('go', 'test', '-fuzz=FuzzReverse', '-fuzztime=30s', '.'),), want_error=True,
    title='Step 2: go test -fuzz generates inputs and finds a failure')}
<h3>37 thousandths of a second</h3>
<p>That is how long it took. <code>Reverse produced invalid UTF-8 "\\xaa\\xd7"</code>. It found a character that consists of two bytes, d7 and aa. This is the Hebrew letter tav. Turned round it is aa and d7, and there is no such character.</p>
<p>Read what it says next. <code>minimizing</code>. The input that it found first was longer. It then tried what one can leave out so that it still goes wrong, until only one single letter was left. This is a great kindness. If somebody brings you an error with a text of 4,000 characters, you search for hours. With one letter you see it.</p>
<p>And then: <code>Failing input written to testdata/fuzz/FuzzReverse/e88481cca056c4be</code>. It has saved it. From now on this input belongs to the ordinary test. And below it stands the command with which you can bring about precisely this one failure as often as you like.</p>
{note('The failing input is written under <code>testdata/fuzz/FuzzReverse/</code>. Commit that file: from then on, plain <code>go test</code> replays it every time, so the bug can never come back silently.', 'tip')}
<h3>Why nobody had found it</h3>
<p>Because everybody who wrote it and tested it writes with letters that take up one byte. It is not stupidity. It is the edge of one&rsquo;s own field of vision. This is the reason for which one gets help from somebody who has no field of vision at all.</p>
<h3>Good seeds</h3>
<p>The fuzzer starts from what you give it. If you only plant &ldquo;hello&rdquo;, then it has a long way to go to a complete address with a colon and slashes. Give it one example of each kind. For a function that reads dates: a proper one, one with a time, one with a zone, an empty text. It will take the parts from them and put them together in a way in which nobody would.</p>
<p>And put in everything that has ever caused trouble. If a customer rang up in March because a name with an apostrophe got lost, then O&rsquo;Brien belongs in the seeds. It is then checked with each ordinary test, and at the same time it is material for new ideas.</p>
''', kw=['go test -fuzz', 'f.Add', 'f.Fuzz', 'properties', 'UTF-8 bug', 'Reverse'])

K.lesson('fix', 'Fixing the bug and fuzzing again', f'''
<h3>Repairing it and asking again</h3>
<p>The repair is easy. Turn round runes instead of bytes. You know this from the chapter on strings. But if you do only this and let the fuzzer run again, it comes back after a few seconds with something new. A byte that is not a character at all, on its own, broken.</p>
<p>If you turn this into runes, then Go replaces it with a special sign, the small diamond with the question mark. Turned round twice you get the diamond and not the broken byte. The first claim is violated.</p>
<p>Now one has to think. What should the function do with rubbish? There is no right answer. It is a decision. The Go tutorial, from which the example is taken, says: refuse. Give back an error.</p>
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
<h3>244,680 attempts</h3>
<p>After this it ran for 5 seconds. <code>execs: 244680</code>. A quarter of a million attempts, and nothing found. <code>new interesting: 27</code> means that 27 times it came upon a way through the code that it did not know yet.</p>
<p>Is the function now free of mistakes? Nobody has proved it. But a quarter of a million attempts by somebody without any prejudice are worth more than three by a well meaning person.</p>
<p>Look at the fuzz test. If Reverse gives back an error, then the test simply stops, <code>return</code>. It is allowed to refuse. It is only not allowed to give back something wrong while claiming that all is well.</p>
{steps('Good properties to fuzz', ['Round trip: decode(encode(x)) equals x.', 'No panic for any input to a parser.', 'Two implementations agree, such as a fast one and a simple one.', 'Output stays inside limits, such as valid UTF-8 or a length bound.', 'Sorting gives a sorted result with the same items.'])}
<h3>Going through the list of properties</h3>
<p>There and back: turning something into JSON and reading it in again. Encrypting and decrypting. Writing a date and reading it.</p>
<p>Never crash: anything that reads something foreign. This is the easiest one, since you do not have to claim anything at all. An empty function body with one call is enough. If it panics, the fuzzer will notice.</p>
<p>Two that have to agree: you have written a quick version and still have the old slow one. Give the same thing to both. If they differ, one of them is wrong. This is wonderful when rebuilding something.</p>
<h3>Before and after in numbers</h3>
<p>Put both runs side by side. The first with three seeds and an error after 0.04 seconds. The second with twelve starting points, <code>0/12</code>, although only four are in the code. Where do the other eight come from? From the memory of the run before. Go keeps interesting inputs in a folder of its own so that the next run does not have to begin from the front.</p>
<p>This explains something that people often find odd. On your computer the fuzzer finds something after two seconds, and with your colleague it needs two minutes. You have been collecting for a week, and they are beginning today. What is saved under <code>testdata</code>, on the other hand, everybody has, since it lies in the project.</p>
''', kw=['fix', 'runes', 'invalid UTF-8', 'fuzz properties', 'round trip'])

K.lesson('more', 'Types, limits and where fuzzing shines', f'''
<h3>Where it is worth it</h3>
<p>A bank vault has a thick door. The window in the toilet is often open. Look for the places where something comes in from outside. There the fuzzer belongs. An uploaded picture. An address in the browser. A file with settings. The header of an email.</p>
<p>A function that calculates the interest from three numbers which come from your own database is not a good place. It would find that interest on minus 9 quintillion comes out strange, and nobody cares.</p>
{table(['Fuzz this', 'Because'], [
    ['JSON, CSV, YAML and config parsers', 'They read untrusted text'],
    ['Image and file decoders', 'Crafted files can crash programs'],
    ['URL, path and query handling', 'Strange characters cause security bugs'],
    ['Compression and encoding', 'Round trips are easy properties'],
    ['Maths with limits', 'Overflow at the edges']])}
<h3>Two kinds of running</h3>
<p>In daily work <code>go test</code> runs only the seeds and everything that was ever found. This takes a few thousandths of a second. At night there is a longer run, ten minutes or an hour, on a computer that has nothing else to do. If it finds something, then in the morning there is a file with one input. The file goes into the project, and somebody repairs it.</p>
{sh(['$ go test ./...                                  # seeds only, fast, every push',
     '$ go test -fuzz=FuzzReverse -fuzztime=10m ./text   # nightly job',
     '$ go test -run=FuzzReverse/e88481cca056c4be         # replay one saved failure',
     '$ go clean -fuzzcache                             # drop the generated corpus'], 'Fuzzing in a project')}
<h3>What may be handed over</h3>
<p>Only simple things. Texts, bytes, numbers, true and false. No structs. If you need an Order, then ask for the parts and put it together yourself in the function: a text for the name, a number for the price. Or ask for bytes, and send them through your JSON reader. Then you are testing it at the same time.</p>
<p>And only one fuzz test can run at a time. With five of them you need five commands one after the other.</p>
<h3>What it has already found</h3>
<p>The people who make Go run it over their own standard library, all the time. It has found hundreds of mistakes, among them some through which one could have brought down a server with a single prepared picture. If even code that thousands of experts have read contains such a thing, then nobody should be ashamed if theirs does too.</p>
<h3>If it finds nothing</h3>
<p>You let it run for an hour, and it is green. This can mean two things. Your function is good. Or the fuzzer does not get past the front door. Look at the number behind &ldquo;new interesting&rdquo;. If it is still at 3 after an hour, then it is stuck, because your function for instance wants a checksum first, and no random input has the right one.</p>
<p>Then help it. Give it a seed that passes the first check. Or call the inner function directly, behind the checksum. And look into the coverage report for which lines were reached. A fuzz test that never gets past line 5 is like a toddler that you have given a remote control without batteries.</p>
''', kw=['fuzz types', 'fuzztime', 'CI', 'parsers', 'security'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<h3>Fuzzing two versions against each other</h3>
<p>In a company somebody rebuilds the function that splits up an address. The old one is slow and works. The new one is ten times as fast. How does one find out whether both do the same? One can compare ten examples, and in each of them they agree.</p>
<p>The fuzz test has three lines. Call the old one. Call the new one. If the two differ, report it. After four seconds there is something: an address with two spaces one after the other. The old one gave back an empty street, the new one an error. Which one is right? Perhaps neither. But now one knows about it and can decide, before the change goes out. The old function stays on in the test file for as long as the new one has not proved itself. After half a year it can go.</p>
{ladder('<p>Know what fuzzing is and run go test -fuzz on a ready made test.</p>',
        '<p>Write FuzzXxx with seeds and simple properties. Commit failures in testdata.</p>',
        '<p>Choose strong properties (round trips, two implementations agree), fuzz parsers in CI at night.</p>',
        '<p>Fuzz structured input by decoding bytes into structs, measure coverage, join OSS-Fuzz style continuous fuzzing.</p>')}
{grow('Run a fuzzer.', 'Write fuzz properties.', 'Fuzz everything that reads input.')}
<h3>Finding properties for a function of your own</h3>
<p>You have a function that cuts a text to at most n characters and puts three dots behind it. <code>Shorten("Good morning", 7)</code>. What always has to be true?</p>
<p>The result is never longer than n. If the text was short enough, it comes back unchanged. If something was cut off, then it ends in three dots. The result is proper UTF-8. And it never crashes, not even with n = 0, n = 2 or n = minus 5.</p>
<p>At the last one you stop short. What should happen with n = 2? There is no room for three dots. You had never thought about it. You have found the first mistake before the fuzzer has even started. This happens nearly every time. The asking alone is worth half of it.</p>
<p>Now write the five sentences as <code>if</code>, hand over a text and a number, and let it run for ten seconds. Most first versions of this function survive for less than one.</p>
<h3>Why coverage matters more than luck</h3>
<p>Imagine a function that only does something wrong if the text begins with &ldquo;GIF8&rdquo; and the ninth byte is a 0. By pure rolling of dice the four letters come together once in 4 billion attempts. At 50,000 attempts per second this is a whole day only for the first door.</p>
<p>The fuzzer watches. As soon as a text begins with a G, one more line of the code is reached. &ldquo;Interesting&rdquo;, it keeps it. With GI again one more. So it needs a few hundred attempts per letter and not 4 billion for all of them. After a second it is through the door. This is the difference between somebody who guesses a number with four digits and somebody who hears a soft click with each right digit.</p>
<h3>A second example: the toy testers of Billund</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a workshop near Billund wooden toys are made. Astrid Holm is responsible for the safety. For a new crane with a rope she has a list. Pull on the rope, 5 kilos. Drop it from the table, three times. Put it into water. All fine.</p>
<p>Then she does what she always does at the end. She takes the crane to the kindergarten across the road, puts it down in the middle, sits down in the corner, and says nothing.</p>
<p>The first child lifts something up with it. The second child sits down on it. The third one winds the rope around the handle, then around the chair, then around the fourth child. Astrid writes. A boy takes off the hook and puts it in his nose. She jumps up. The hook was on her list, &ldquo;Test hook: holds 2 kilos.&rdquo; It had not occurred to anybody that it fits into a nose.</p>
<p>&ldquo;What were you doing before the hook came off?&rdquo; she asks. The boy shows her everything, with the chair, the rope and the song. She tries out what is needed. The chair is not needed. Neither is the rope. Turn it twice to the left, and it comes off. Now it says so on her card, one line. In the workshop they understand it at once.</p>
<p>The hook gets a pin. On the list there is from now on &ldquo;Hook, twice to the left&rdquo;. It is checked with each new model, even with the cars, which do not have a hook at all. &ldquo;It does not cost anything,&rdquo; says Astrid.</p>
<p>A young colleague asks how she can know what the children should do for it to be right. &ldquo;I do not know that,&rdquo; she says. &ldquo;I do not have a list for them. I only know what must never happen. Nobody bleeds. Nothing fits into a nose. And afterwards it still has to be a crane.&rdquo;</p>
<p>A teacher asks whether she gives the children new toys each time. &ldquo;The ones who find a new way of doing it get to go first the next time,&rdquo; she says. &ldquo;Emil discovered that one can take off the wheels. After that I gave him everything that has wheels.&rdquo;</p>
<p>After an afternoon in which nothing happened, she writes on the card: &ldquo;11 children, 3 hours, nothing found.&rdquo; The boss would like it to say &ldquo;safe&rdquo;. She shakes her head. &ldquo;It says what we did,&rdquo; she says. &ldquo;And not what we hope.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Fuzzing is something for security experts and takes weeks to set up.&rdquo; In Go it is a function with ten lines, and the command has been there since you installed Go. Ten seconds are often enough for the first find. Take the function in your project that takes apart some text from outside, claim only that it does not crash, and let it run while you fetch a coffee.</p>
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
<p>Take something that you do every day and say what always has to be true, no matter what happens beforehand. After locking up, the door cannot be opened. After sorting, there are as many books as before. After packing and unpacking, nothing is missing. Three sentences, without a single example in them. These are properties.</p>
<p>And answer: what does <code>go test</code> do with a fuzz test if you do not say <code>-fuzz</code>? What is in the folder testdata/fuzz, and why does it belong in the project?</p>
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
