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
{talk('In Go, when something can go wrong, the function returns an error as its last result, and the caller checks it straight away. There are no hidden exceptions jumping out of the code. It is like a delivery app telling you plainly that the shop is closed, instead of the order silently vanishing. An error is any value with an Error method that returns a message. errors dot New makes a simple one, and fmt dot Errorf makes one with details filled in.')}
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
{note('Error messages start with a small letter and have no full stop at the end, because they are often joined: "reading age: invalid syntax".', 'tip')}
''', kw=['error', 'errors.New', 'fmt.Errorf', 'if err != nil', 'sentinel error', 'error handling'])

K.lesson('wrap', 'Wrapping, errors.Is and errors.As', f'''
{talk('As an error travels up through your functions, each layer adds a few words of context, like labels on a parcel moving through post offices. With the percent w verb the old error stays inside the new one, so you get a chain. errors dot Is walks down the chain looking for a particular error value. errors dot As walks down looking for a particular error type and fills in a variable, so you can read its fields. Try breaking the chain with percent v in the animation.')}
{viz('goerrwrap')}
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
{table(['Tool', 'Use it to'], [
    ['<code>fmt.Errorf("ctx: %w", err)</code>', 'Add context and keep the cause'],
    ['<code>errors.Is(err, target)</code>', 'Ask: is this, or does it wrap, that value'],
    ['<code>errors.As(err, &target)</code>', 'Get an error of a certain type out of the chain'],
    ['<code>errors.AsType[*fs.PathError](err)</code> (Go 1.26)', 'Same as As, with generics: returns the value and ok'],
    ['<code>errors.Join(e1, e2)</code> (Go 1.20)', 'Combine several errors into one'],
    ['<code>errors.Unwrap(err)</code>', 'Get the next error in the chain']])}
''', kw=['wrapping', '%w', 'errors.Is', 'errors.As', 'errors.AsType', 'errors.Unwrap', 'fs.ErrNotExist', 'PathError'])

K.lesson('custom', 'Your own error types', f'''
{talk('When callers need more than a message, make your own error type: a struct with fields and an Error method. For example a form check can report which field was wrong and why. Callers then use errors dot As to get the struct back. To report several problems at once, collect them and use errors dot Join. The joined error prints each one on its own line, and errors dot Is still finds any of them.')}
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
''', kw=['custom error', 'error type', 'errors.Join', 'validation errors'])

K.lesson('panic', 'When to panic', f'''
{talk('Errors are for things that can go wrong in normal life: a missing file, a bad password, a network that is down. Panic is for bugs, situations that should never happen if the code is right, like an index past the end of a slice. A panic stops the goroutine and, unless something recovers it, the whole program. Libraries should return errors and almost never panic. Servers often add a recover at the top of each request so one bad request cannot bring down the whole site.')}
{versus('Error against panic', ['Question', 'Return an error', 'Panic'], [
    ['Expected in real use', 'Yes: missing file, bad input, timeout', 'No'],
    ['Caller can fix or retry', 'Yes', 'Usually not'],
    ['Examples', 'os.Open, strconv.Atoi, http.Get', 'nil map write, index out of range, regexp.MustCompile on a bad pattern'],
    ['Library code', 'Almost always', 'Only for programmer mistakes']], 'Return errors, and keep panics for bugs.')}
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
''', kw=['panic', 'recover', 'MustCompile', 'error versus panic', 'programmer error'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Return an error, check if err != nil, print it.</p>',
        '<p>Wrap with %w, use errors.Is and errors.As, write sentinel errors.</p>',
        '<p>Custom error types, errors.Join, AsType, handling each error once (either log it or return it, not both).</p>',
        '<p>Designing an error API for a library, stack traces with structured logging, and turning errors into HTTP status codes at the edge.</p>')}
{grow('Check errors.', 'Wrap and inspect them.', 'Design errors for others.')}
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
