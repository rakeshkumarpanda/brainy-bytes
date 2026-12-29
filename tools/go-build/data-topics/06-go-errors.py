# Data 2.3: errors. Checked against the errors package docs (New, Is, As, Unwrap, Join, ErrUnsupported, and AsType added
# in Go 1.26), the fmt.Errorf docs (%w, several %w verbs since Go 1.20), the Go blog "Working with Errors in Go 1.13",
# the Go blog "Errors are values", and the io/fs package docs (ErrNotExist, PathError).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-errors')
K = Kit()

K.lesson('values', 'Errors are values', f'''
<h3>The pizza that does not come</h3>
<p>You order a pizza. An hour passes, then two. Nobody rings. At some point you telephone. &ldquo;Oh, the oven is broken, since six o&rsquo;clock.&rdquo; The broken oven is not the bad thing. The bad thing is that nobody told you.</p>
<p>The other pizzeria rings after five minutes. &ldquo;I am sorry, our oven is broken. Do you want a salad, or shall we cancel it?&rdquo; You are annoyed for a moment, and then you decide.</p>
<p>In Go every function that can go wrong is the second pizzeria. It gives back two things. The result, and next to it an error. If the error is nil, then all is well. If not, it says what was going on, and you decide.</p>
{gorun('basic', """
package main

import (
	"errors"
	"fmt"
	"strconv"
)

var ErrTooYoung = errors.New("too young to vote")

func canVote(ageText string) (bool, error) {
	age, err := strconv.Atoi(ageText)
	if err != nil {
		return false, fmt.Errorf("reading age %q: %w", ageText, err)
	}
	if age < 18 {
		return false, ErrTooYoung
	}
	return true, nil
}

func main() {
	for _, in := range []string{"21", "15", "abc"} {
		ok, err := canVote(in)
		if err != nil {
			fmt.Println("error:", err)
			continue
		}
		fmt.Println(in, "can vote:", ok)
	}
}
""", {9: 'A sentinel error: one shared value callers can compare against. Names start with Err.',
      13: 'Check the error at once. This pattern is the heart of Go.',
      14: 'Add context with %w so the original error is kept inside.',
      19: 'nil means success.',
      25: 'Handle it and move on.'})}
<h3>Three people who want to vote</h3>
<p>&ldquo;21&rdquo; is turned into a number, it is over 18, so true and nil. The program prints that this one may vote.</p>
<p>&ldquo;15&rdquo; is a number, but too small. The function gives back <code>ErrTooYoung</code>. This is an error with a name that was created once at the top, so that others can ask about precisely this one.</p>
<p>&ldquo;abc&rdquo; is not even a number. <code>Atoi</code> complains, and the function passes this on, with a few words in front of it. Read the line slowly: <code>reading age "abc": strconv.Atoi: parsing "abc": invalid syntax</code>. From left to right you see what one was trying to do, with what, and why it did not work. You could repair it without having seen the program.</p>
<h3>Why there are no exceptions</h3>
<p>In many languages a mistake is thrown. It flies up through all the floors until somebody catches it, or until it breaks through the roof. In the code one cannot see it. A line looks harmless, <code>save(order)</code>, and behind it there are six ways of leaving.</p>
<p>In Go you see each place at which something can go wrong, because an <code>if err != nil</code> stands there. It is a lot of typing, and people complain about it. But when you are looking for a fault at three o&rsquo;clock in the morning, you will be grateful for each one.</p>
<h3>How to write a good message</h3>
<p>Say what you were trying to do, and with what. Small letters, no full stop, since it is going to be put together with others. &ldquo;reading age&rdquo;, not &ldquo;Error: Failed to read the age!!&rdquo;. If every floor adds a few words, a sentence comes out at the end. If every floor says &ldquo;error occurred&rdquo;, then you get &ldquo;error occurred: error occurred: error occurred&rdquo;, and this has really been seen.</p>
{note('Error messages start with a small letter and have no full stop at the end, because they are often joined: "reading age: invalid syntax".', 'tip')}
<h3>Three things you can do with an error</h3>
<p>When an error arrives, there are only a few sensible answers. Do something about it: try again, take a default value, ask the user. Pass it on, with one or two words of context. Or stop everything, if one cannot go on without it, when starting a server for example.</p>
<p>What you should not do is two of them at once. Many people write the error into the log and then pass it on. The next floor writes it into the log too, and so does the one after that. In the end the same fault stands there four times, and somebody who is looking for it at night believes that there were four. So: either deal with it or pass it on. Whoever deals with it at the end also writes it down.</p>
<h3>Keep the happy path on the left</h3>
<p>Look at <code>canVote</code> once more. The errors are checked, and in each case one leaves straight away. What is left at the end stands all the way to the left, <code>return true, nil</code>. One can read the normal case from top to bottom without going into any brackets. In other languages one sees programs in which the normal case stands five steps in, like the last doll in a row of dolls. In Go it is considered good manners to avoid this.</p>
''', kw=['error', 'errors.New', 'fmt.Errorf', 'if err != nil', 'sentinel error', 'error handling'])

K.lesson('wrap', 'Wrapping, errors.Is and errors.As', f'''
<h3>The parcel with many stamps</h3>
<p>A parcel comes back. On it there is a sticker, &ldquo;Address does not exist&rdquo;. The post office in the village puts it into an envelope and writes on it, &ldquo;Came back from the district&rdquo;. The office in the town puts this into a larger one, &ldquo;Return from the village&rdquo;. In the end you hold a thick envelope. On the outside you see the last station, and if you open one after the other, then you get to the cause.</p>
<p><code>fmt.Errorf("open config: %w", err)</code> puts the old error into a new envelope. <code>%w</code> stands for &ldquo;wrap&rdquo;.</p>
{viz('goerrwrap')}
<h3>Unpacking layer by layer</h3>
<p>In the animation there is at the bottom &ldquo;file does not exist&rdquo;. Three functions put it in, open config, load settings, start server. main prints the whole and gets a sentence that one can read: start server: load settings: open config: file does not exist.</p>
<p>Then main asks, &ldquo;Is there a &rsquo;file does not exist&rsquo; in it somewhere?&rdquo; <code>errors.Is</code> opens the outermost one. No. The next one. No. The third. No. The fourth, there it is. Yes.</p>
<p>And now main can do something sensible. If the file is missing, create a new one with default values. If permission is missing, then tell somebody. You can choose the other base error in the animation and see that the answer is then no.</p>
<h3>When somebody takes a photograph instead</h3>
<p>Tick the box with <code>%v</code>. Now somebody in the middle does not put the envelope in, but copies down what is on it and throws it away. The text looks precisely the same. But whoever unpacks it finds a sheet of paper and nothing behind it. <code>errors.Is</code> says no.</p>
<p>This is a mistake that one does not see when reading the message. It shows up when the program does not create the file, although it should have. A single letter.</p>
{gorun('wrap', """
package main

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
)

func openConfig(path string) error {
	_, err := os.Open(path)
	if err != nil {
		return fmt.Errorf("open config: %w", err)
	}
	return nil
}

func start() error {
	if err := openConfig("/no/such/app.yaml"); err != nil {
		return fmt.Errorf("start server: %w", err)
	}
	return nil
}

func main() {
	err := start()
	fmt.Println(err)
	fmt.Println(errors.Is(err, fs.ErrNotExist))

	var pe *fs.PathError
	if errors.As(err, &pe) {
		fmt.Println("op:", pe.Op, "path:", pe.Path)
	}
	fmt.Println(errors.Unwrap(errors.Unwrap(err)) == pe)
}
""", {11: 'os.Open fails with a *fs.PathError that wraps fs.ErrNotExist.',
      13: 'First layer of context.',
      20: 'Second layer.',
      27: 'Is looks through every layer for fs.ErrNotExist.',
      29: 'As finds the first error of type *fs.PathError and stores it in pe.',
      33: 'Unwrap peels one layer at a time.'})}
<h3>Asking for a kind instead of a value</h3>
<p><code>errors.Is</code> asks, &ldquo;Is it precisely this one?&rdquo; <code>errors.As</code> asks, &ldquo;Is there one of this kind in it, and if so, give it to me.&rdquo; In the program one gets the <code>PathError</code> out in this way, and on it one can read what was being done, open, and with which file, /no/such/app.yaml.</p>
<p>The last line unpacks by hand, twice, and lands at the same one. true. One never does this in real life. It is only there so that you believe that they really are envelopes in one another.</p>
{table(['Tool', 'Use it to'], [
    ['<code>fmt.Errorf("ctx: %w", err)</code>', 'Add context and keep the cause'],
    ['<code>errors.Is(err, target)</code>', 'Ask: is this, or does it wrap, that value'],
    ['<code>errors.As(err, &target)</code>', 'Get an error of a certain type out of the chain'],
    ['<code>errors.AsType[*fs.PathError](err)</code> (Go 1.26)', 'Same as As, with generics: returns the value and ok'],
    ['<code>errors.Join(e1, e2)</code> (Go 1.20)', 'Combine several errors into one'],
    ['<code>errors.Unwrap(err)</code>', 'Get the next error in the chain']])}
<h3>Not every envelope belongs outside</h3>
<p>Sometimes one does not want the cause to go out. If your package uses a certain database today and you wrap its errors with <code>%w</code>, then others will build on it. If you change the database next year, their code breaks. In that case take <code>%v</code>, or an error of your own. So the <code>%v</code> is not wrong. It just has to be on purpose.</p>
<h3>A decision table for the caller</h3>
<p>Imagine that you are writing the program that calls <code>start</code>. What do you do with the error? Write it down like this, before you write any code.</p>
<p>Is &ldquo;not exist&rdquo; in it? Then create a file with default values and go on. Is &ldquo;permission&rdquo; in it? Then say to the person which file it is and which right is missing, and stop. Is it something else? Then print the whole sentence and stop.</p>
<p>For the first two you need <code>errors.Is</code>. For the file name <code>errors.As</code>. For the third you need nothing at all, only the text. And you see: whoever wrote <code>openConfig</code> had to know nothing about all this. They have packed in what happened. What follows from it is decided by the one who has the overall view.</p>
<h3>Never compare the text</h3>
<p>It is tempting to write <code>if err.Error() == "file does not exist"</code>. This works until somebody improves the wording, adds a word in front, or the program runs on a computer set to a different system. In the output above, by the way, it does not say &ldquo;file does not exist&rdquo; at all but &ldquo;no such file or directory&rdquo;, since this is what Linux says. <code>errors.Is</code> nevertheless says true. The text is for people. For programs there are values and types.</p>
''', kw=['wrapping', '%w', 'errors.Is', 'errors.As', 'errors.AsType', 'errors.Unwrap', 'fs.ErrNotExist', 'PathError'])

K.lesson('custom', 'Your own error types', f'''
<h3>The doctor&rsquo;s note</h3>
<p>&ldquo;I am ill.&rdquo; This is a message. &ldquo;Flu, off work until the 14th, not infectious from Thursday on.&rdquo; This is a form with fields with which the office can do something.</p>
<p>If the caller is only supposed to read the error, then a text is enough. If they are to do something with it, then give them fields.</p>
{gorun('custom', """
package main

import (
	"errors"
	"fmt"
)

type FieldError struct {
	Field  string
	Reason string
}

func (e *FieldError) Error() string {
	return e.Field + ": " + e.Reason
}

func validate(name string, age int) error {
	var errs []error
	if name == "" {
		errs = append(errs, &FieldError{"name", "must not be empty"})
	}
	if age < 0 {
		errs = append(errs, &FieldError{"age", "must not be negative"})
	}
	return errors.Join(errs...)
}

func main() {
	fmt.Println(validate("Asha", 9) == nil)
	err := validate("", -1)
	fmt.Println(err)
	var fe *FieldError
	if errors.As(err, &fe) {
		fmt.Println("first bad field:", fe.Field)
	}
}
""", {8: 'A custom error type with useful fields.',
      13: 'The Error method makes *FieldError an error.',
      25: 'errors.Join returns nil when the list is empty.',
      30: 'Two problems, printed on two lines.',
      32: 'As finds the first *FieldError inside the joined error.'})}
<h3>A form with two mistakes</h3>
<p><code>FieldError</code> is a struct with a field name and a reason. Because it has an <code>Error()</code> method, it fits the notice <code>error</code>. You know this from the last chapter. This is the whole magic of errors in Go, a notice with one single method.</p>
<p><code>validate</code> checks name and age. It does not stop at the first. You know those websites on which you correct the date, press Send, and only then learn that the telephone number is wrong as well. And then the postcode. Here both are collected, and <code>errors.Join</code> makes one out of them. Two lines come out: name: must not be empty, and age: must not be negative.</p>
<p>If the list is empty, then Join gives back nil. This is why the first line of the output is <code>true</code>, everything was fine with Asha.</p>
<p>Then <code>errors.As</code> takes out the first FieldError, and one can ask for the field: name. With it a web page can mark the right box in red.</p>
<h3>Three kinds, and which one you need</h3>
<p>Is a text enough? <code>fmt.Errorf</code>. Does somebody want to ask, &ldquo;Is it this case?&rdquo; Then a named one, <code>var ErrNotFound = errors.New("not found")</code>. Does somebody need details? Then a type of its own. Begin at the top and only go further when somebody really needs it. Most programs have hundreds of the first kind, ten of the second and two of the third.</p>
<h3>An example from a shop</h3>
<p>You are building the payment for a web shop. What can go wrong, and what does the page have to do then?</p>
<p>The card was declined: show a friendly text and offer another way of paying. There are too few in stock: show how many there still are. The payment service is not answering: try again in two seconds. For the first one, a named error is enough, <code>ErrDeclined</code>. For the second a number is needed, so a type with a field <code>Left</code>. For the third perhaps a type with a method <code>Temporary()</code>.</p>
<p>You notice that the question is never, &ldquo;Which errors are there?&rdquo; It is, &ldquo;What does somebody want to do differently?&rdquo; If in two cases exactly the same thing happens, then you do not need two kinds of error.</p>
''', kw=['custom error', 'error type', 'errors.Join', 'validation errors'])

K.lesson('panic', 'When to panic', f'''
<h3>Fire alarm and doorbell</h3>
<p>If somebody is standing at the door, it rings. One goes there and opens it. If the house is on fire, one presses the red button, everybody runs out, and nobody finishes writing their email.</p>
<p>An error is the doorbell. It belongs to everyday life. A panic is the red button. Everything stops.</p>
{versus('Error against panic', ['Question', 'Return an error', 'Panic'], [
    ['Expected in real use', 'Yes: missing file, bad input, timeout', 'No'],
    ['Caller can fix or retry', 'Yes', 'Usually not'],
    ['Examples', 'os.Open, strconv.Atoi, http.Get', 'nil map write, index out of range, regexp.MustCompile on a bad pattern'],
    ['Library code', 'Almost always', 'Only for programmer mistakes']], 'Return errors, and keep panics for bugs.')}
<h3>What is a fire</h3>
<p>A file is missing: doorbell. The customer has mistyped: doorbell. The network is gone: doorbell. You reach for the seventh place in a list with five: this is a mistake in the program itself. Here somebody has thought wrongly, and nobody can say what is right now. To go on would be worse than to stop.</p>
<p>If somebody in your office pressed the red button each time the bell rang, then nobody would come to work any more. So do not use panic to signal that a customer was not found.</p>
{gorun('must', """
package main

import (
	"fmt"
	"regexp"
)

var pinRe = regexp.MustCompile(`^[0-9]{6}$`)

func main() {
	fmt.Println(pinRe.MatchString("411001"), pinRe.MatchString("41100A"))

	_, err := regexp.Compile(`[a-`)
	fmt.Println(err != nil)
}
""", {8: 'Must functions panic on error. Fine for patterns fixed in the code, checked when the program starts.',
      13: 'For patterns that come from users, use Compile and handle the error.'})}
<h3>When a stop is right after all</h3>
<p><code>regexp.MustCompile</code> builds a search pattern, and if it is wrong, it panics. The pattern for a postcode with six digits is firmly written in the code. If there is a typing mistake in it, then it is a mistake of yours, and it should turn up when starting and not three weeks later with the first customer. 411001 fits, 41100A does not.</p>
<p>If the pattern comes from a user, you take <code>Compile</code> and get an error. <code>[a-</code> is broken, so true, there is one. The word Must in a name always says: only use me if you are sure.</p>
<h3>Catching it</h3>
<p>With <code>defer</code> and <code>recover</code> a panic can be stopped before it brings down the whole program. Web servers do this for each request. If one page goes wrong, then the one visitor gets a &ldquo;sorry&rdquo;, and the other 5,000 notice nothing. Do this at one single place, right at the top. Whoever puts a recover everywhere has built a house in which one can no longer hear the fire alarm.</p>
<h3>What it looks like when it bangs</h3>
<p>When a panic is not caught, Go prints what happened, then the word <code>goroutine</code>, and below it a list of all the functions that were being carried out at that moment, with file and line. The topmost one of your own is nearly always the right place to look. Beginners are frightened by the length of it and close the window. Do not. Read the first line, then look for the first file name that you know. In nine of ten cases you have found it in under a minute.</p>
<p><code>index out of range [5] with length 3</code>, for example, tells you nearly everything. Somebody wanted the sixth of three. The question is only where the 5 came from.</p>
''', kw=['panic', 'recover', 'MustCompile', 'error versus panic', 'programmer error'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Return an error, check if err != nil, print it.</p>',
        '<p>Wrap with %w, use errors.Is and errors.As, write sentinel errors.</p>',
        '<p>Custom error types, errors.Join, AsType, handling each error once (either log it or return it, not both).</p>',
        '<p>Designing an error API for a library, stack traces with structured logging, and turning errors into HTTP status codes at the edge.</p>')}
{grow('Check errors.', 'Wrap and inspect them.', 'Design errors for others.')}
<h3>A second example: the mountain hut of the Zgraggens</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The hut of the Zgraggen family lies at 2,400 metres. Everything comes up by the goods lift, twice a week. Vreni orders by telephone in the valley. Bread, cheese, 40 eggs, gas.</p>
<p>One Wednesday the basket comes up, and in it there is a note: &ldquo;Not possible.&rdquo; Nothing else. Vreni turns it over. She rings the shop. The shop says, &ldquo;We gave everything to the lift.&rdquo; The lift says, &ldquo;We got a note from the warehouse.&rdquo; The warehouse says, &ldquo;Ah yes, the gas. We are not allowed to transport gas in this wind.&rdquo; It took two hours. The eggs had been standing in the warehouse all day, by the way. Nobody had said that this was only about the gas.</p>
<p>Her son Reto makes a rule that everybody knows. Whoever passes a note on writes on it what they were doing, and pins the old one behind it. Next time it says at the top, &ldquo;Lift: basket only half full.&rdquo; Behind it, &ldquo;Warehouse: gas not loaded.&rdquo; And behind it the original of the weather service: &ldquo;Wind over 60 km/h.&rdquo; Vreni does not have to telephone. She flips to the last sheet. If it says wind, she waits until tomorrow. If it says &ldquo;not in stock&rdquo;, she orders somewhere else. If it says &ldquo;bill not paid&rdquo;, she calls Reto.</p>
<p>A temporary worker at the lift finds the bundle of sheets untidy. He copies the texts out nicely onto one sheet and throws the rest away. Everything is on it. But the weather service had a small table on the back, wind at noon, wind in the evening, and that is what Vreni had wanted to look at.</p>
<p>When the shop makes a mistake on the list, Vreni does not ring each time. She goes through the entire delivery first. &ldquo;Eggs: 4 instead of 40. Cheese: the wrong one. Milk: sour.&rdquo; One telephone call. In her first year she had called three times, and the third time nobody had answered.</p>
<p>There is also a red lever at the lift. It stops everything at once, in both directions. In all the years it has been pulled twice. Once because the cable was running off the wheel. And once by a guest who wanted to say that the soup was cold. Since then there has been a glass plate in front of it.</p>
<p>&ldquo;What do you do if the basket just comes up empty and there is no note in it?&rdquo; asks a hiker. Vreni thinks about it. &ldquo;That is the worst thing,&rdquo; she says. &ldquo;Then I do not know whether I should be waiting.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;I can put an underscore in place of the error, it never happens anyway.&rdquo; <code>result, _ := doSomething()</code>. This is the empty basket. For a while all is well. Then the disk is full, writing goes wrong, nobody has looked, and the program cheerfully reports that everything has been saved. If you really do not want to do anything, then write in a comment why. If nothing occurs to you to write there, then you should handle the error.</p>
{task('safediv', 'e', 'Safe division', '<p>Write <code>div(a, b int) (int, error)</code> that returns the error <code>division by zero</code> when b is 0. The program should print <code>5 &lt;nil&gt;</code> and then <code>0 division by zero</code>.</p>', """
package main

import "fmt"

func div(a, b int) (int, error) {
	return a / b, nil
}

func main() {
	fmt.Println(div(10, 2))
}
""", """
package main

import (
	"errors"
	"fmt"
)

func div(a, b int) (int, error) {
	if b == 0 {
		return 0, errors.New("division by zero")
	}
	return a / b, nil
}

func main() {
	fmt.Println(div(10, 2))
	fmt.Println(div(1, 0))
}
""", '5 <nil>\n0 division by zero\n', 'Check b == 0 first and return errors.New.')}
''', kw=['beginner', 'expert', 'safe division'])

K.lesson('recap', 'Chapter summary', f'''
<p>Remember the last three things that went wrong for you. A cancelled train, a form, a declined card. Was the message good? Did it say what somebody was trying to do, with what, and why it did not work? Rewrite the worst of them in the Go style, with colons: &ldquo;booking seat: train 507: sold out&rdquo;.</p>
<p>And answer: what is the difference between <code>%w</code> and <code>%v</code>? If your answer contains an envelope and a photograph, then you will not forget it any more.</p>
{recap([
    '<b>Errors are values</b>: return them last, check them at once, nil means success.',
    '<b>Context</b>: fmt.Errorf with %w wraps the cause. Messages are lower case without a full stop.',
    '<b>Inspect</b>: errors.Is for values, errors.As or AsType (1.26) for types, Unwrap for one layer.',
    '<b>Custom types and Join</b> carry details and several problems at once.',
    '<b>Panic</b> only for bugs. Libraries return errors.'],
    'Data 3.1: generics.')}
''', kw=['summary'])

K.quiz('e', 'What does a nil error mean?', ['Something failed', 'Success', 'Unknown', 'The function panicked'], 1, 'No error.', 'nil error means all went well.')
K.quiz('e', 'Which verb in fmt.Errorf keeps the original error inside?', ['%v', '%w', '%s', '%e'], 1, 'w for wrap.', '%w wraps, %v only copies the text.')
K.quiz('e', 'Where does the error usually go in a result list?', ['First', 'Last', 'Middle', 'In a global'], 1, 'Convention.', '(value, error).')
K.quiz('e', 'What is a sentinel error?', ['A panic', 'A shared error value callers compare against, like io.EOF', 'A log line', 'A goroutine'], 1, 'Named value.', 'var ErrX = errors.New(...).')
K.quiz('m', 'Which function finds a value anywhere in a wrapped chain?', ['errors.As', 'errors.Is', 'errors.Unwrap', '=='], 1, 'Is for values.', 'errors.Is walks the chain.')
K.quiz('m', 'Which function pulls out an error of a certain type?', ['errors.Is', 'errors.As', 'errors.New', 'fmt.Errorf'], 1, 'As for types.', 'It fills the target variable.')
K.quiz('m', 'What does errors.Join return for an empty list?', ['An empty error', 'nil', 'It panics', '"no errors"'], 1, 'Nothing joined.', 'Join of no non nil errors is nil.')
K.quiz('m', 'Why use %w and not %v when adding context?', ['Faster', 'So callers can still find the cause with errors.Is and As', 'Prettier text', 'Required by the compiler'], 1, 'Keep the chain.', '%v breaks it.')
K.quiz('h', 'What does errors.AsType[*fs.PathError](err) return (Go 1.26)?', ['bool only', 'The *fs.PathError and an ok bool', 'An error', 'A slice'], 1, 'Generic As.', 'It returns the typed value and whether it was found.')
K.quiz('h', 'Should a library panic on a missing file?', ['Yes', 'No, return an error', 'Only on Windows', 'Only in tests'], 1, 'Expected failure.', 'Missing files are normal life.')
K.quiz('x', 'Interview: what is wrong with logging an error and also returning it?', ['Nothing', 'The same failure is reported several times up the stack, which floods logs', 'It panics', 'It loses the error'], 1, 'Handle once.', 'Either handle it (log) or return it with context.')

K.calc('e', 'canVote is called with "21", "15" and "abc". How many calls return an error?', '2', '15 is too young, abc is not a number.', ['"21" works.', '"15" gives ErrTooYoung.', '"abc" gives a parse error.', eq('2 errors')], check=2)
K.calc('e', 'start wraps openConfig which wraps the os.Open error. How many fmt.Errorf layers?', '2', 'Count the wraps.', ['open config: one.', 'start server: two.', eq('2 layers')], check=2)
K.calc('m', 'In the wrap program, how many errors are in the chain from start() down to fs.ErrNotExist inclusive?', '4', 'Count each link.', ['start server.', 'open config.', '*fs.PathError, then fs.ErrNotExist.', eq('4 errors')], check=4)
K.calc('m', 'validate("", -1) joins how many errors?', '2', 'Both checks fail.', ['name is empty.', 'age is negative.', eq('2 errors')], check=2)
K.calc('h', 'A function is called 1000 times and fails 2 percent of the time. How many errors to handle?', '20', 'Rate times calls.', ['2 / 100.', '&times; 1000.', eq('20')], check=20)
K.calc('h', 'A request passes through 5 layers and each both logs and returns the error. How many log lines for one failure?', '5', 'Once per layer.', ['Every layer logs.', '5 layers.', eq('5 lines instead of 1')], check=5)

K.must('Errors are values', 'Return (value, error). Check if err != nil at once. nil is success.')
K.must('Make them', 'errors.New for fixed text, fmt.Errorf with %w to add context. Lower case, no full stop.')
K.must('Inspect', 'errors.Is for values, errors.As and AsType (Go 1.26) for types, Unwrap for one layer, Join for many.')
K.must('Custom', 'A struct with Error() string. Use pointer receivers and errors.As to read fields.')
K.must('Panic', 'Only for bugs and Must helpers at start up. Handle each error once.')

T = K.topic(
    slug='go-errors', topic='go-errors', step=(2, 'Types and behaviour', 'go-d2', 'Structs, pointers, methods, interfaces and errors.', 'Intermediate'),
    title='Errors', short='Errors', badge='2.3', minutes=45,
    lead='Handle failure the Go way: errors as values, adding context with %w, finding causes with errors.Is and errors.As, custom error types, Join, and when to panic.',
    desc='Go errors, error interface, errors.New, fmt.Errorf, %w, wrapping, errors.Is, errors.As, errors.AsType Go 1.26, errors.Unwrap, errors.Join, sentinel errors, custom error types, fs.ErrNotExist, PathError, panic versus error',
    summary='Errors as values, wrapping, Is, As, AsType, Join, custom types and panic rules.',
    keywords=['error', 'errors.Is', 'errors.As', '%w', 'panic'],
    recap='<p>Go treats errors as ordinary values. Wrap them with context, inspect them with Is and As, and save panics for real bugs.</p>',
    added='2026-12-03')
