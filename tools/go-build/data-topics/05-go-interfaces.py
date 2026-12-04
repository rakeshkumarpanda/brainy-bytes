# Data 2.2: interfaces. Checked against the Go specification (interface types, method sets, implementing an interface,
# type assertions, type switches, the predeclared any), Effective Go (interfaces, conversions, the Stringer convention),
# the Go FAQ (why is my nil error value not equal to nil) and the io and fmt package docs (io.Reader, io.Writer,
# fmt.Stringer).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-interfaces')
K = Kit()

K.lesson('what', 'Interfaces: what a thing can do', f'''
{talk('An interface lists methods, and any type that has those methods fits it. Think of a phone charger socket. The socket does not care which brand of phone you plug in, only that the plug has the right shape. In Go you never write that a type implements an interface. If the methods are there, it fits, and the compiler checks it for you. This lets you write one function that works with many types, such as a total area function for circles and squares.')}
{gorun('shapes', """
package main

import (
	"fmt"
	"math"
)

type Shape interface {
	Area() float64
}

type Circle struct{ R float64 }
type Square struct{ S float64 }

func (c Circle) Area() float64 { return math.Pi * c.R * c.R }
func (s Square) Area() float64 { return s.S * s.S }

func total(shapes []Shape) float64 {
	sum := 0.0
	for _, s := range shapes {
		sum += s.Area()
	}
	return sum
}

func main() {
	all := []Shape{Circle{R: 1}, Square{S: 2}, Square{S: 3}}
	fmt.Printf("%.2f\\n", total(all))
}
""", {9: 'Shape is any type with an Area method returning float64.',
      16: 'Circle has Area, so it is a Shape. No implements keyword.',
      19: 'total works for every Shape, even ones written later.',
      22: 'The right Area method is picked at run time.'})}
{note('Keep interfaces small. The most useful ones in the standard library have one or two methods: io.Reader, io.Writer, fmt.Stringer, error.', 'tip')}
''', kw=['interface', 'implicit implementation', 'method set', 'polymorphism', 'duck typing'])

K.lesson('inside', 'Inside an interface value', f'''
{talk('An interface variable holds two things: which concrete type is inside, and the value itself, or a pointer to it. When you call a method, Go uses the type part to find the right method. An interface is nil only when both parts are empty. This explains the most famous Go puzzle: a nil pointer put into an interface is not a nil interface, because the type part is filled in. Pick a nil Circle pointer in the animation to see it.')}
{viz('goiface')}
{gorun('nilerr', """
package main

import "fmt"

type MyErr struct{}

func (e *MyErr) Error() string { return "my error" }

func check(fail bool) error {
	var p *MyErr
	if fail {
		p = &MyErr{}
	}
	return p
}

func checkFixed(fail bool) error {
	if fail {
		return &MyErr{}
	}
	return nil
}

func main() {
	fmt.Println(check(false) == nil)
	fmt.Println(checkFixed(false) == nil)
}
""", {10: 'A typed nil pointer.',
      14: 'Returning it as error fills the type part with *MyErr.',
      20: 'Return a plain nil for success.',
      24: 'false: the interface holds (*MyErr, nil), which is not nil.',
      25: 'true: both parts are empty.'})}
''', kw=['interface value', 'dynamic type', 'nil interface', 'typed nil', 'nil error gotcha'])

K.lesson('assert', 'Type assertions, type switches and any', f'''
{talk('Sometimes you need the concrete value back out of an interface. A type assertion asks: is it really a Circle? With the comma ok form you get a yes or no instead of a panic. A type switch checks several types in one go, like sorting parcels by their label. The empty interface, written any, has no methods, so every type fits it. It is useful for things like fmt dot Println, but you lose type safety, so use it sparingly.')}
{gorun('switch', """
package main

import "fmt"

func describe(v any) string {
	switch x := v.(type) {
	case int:
		return fmt.Sprint("int doubled is ", x*2)
	case string:
		return "string of length " + fmt.Sprint(len(x))
	case []int:
		return fmt.Sprint("slice with ", len(x), " items")
	case nil:
		return "nothing"
	default:
		return fmt.Sprintf("something else: %T", x)
	}
}

func main() {
	fmt.Println(describe(21))
	fmt.Println(describe("Go"))
	fmt.Println(describe([]int{1, 2}))
	fmt.Println(describe(nil))
	fmt.Println(describe(2.5))

	var v any = "hello"
	s, ok := v.(string)
	n, ok2 := v.(int)
	fmt.Println(s, ok, n, ok2)
}
""", {5: 'any is another name for interface{}: every type fits.',
      6: 'A type switch. In each case x has the type of that case.',
      15: '%T prints the dynamic type.',
      27: 'Assertion with comma ok: s = "hello", ok = true.',
      28: 'Wrong type: n = 0 and ok2 = false. Without ok it would panic.'})}
''', kw=['type assertion', 'comma ok', 'type switch', 'any', 'empty interface', '%T'])

K.lesson('std', 'Interfaces you meet every day', f'''
{talk('The standard library is built on a few tiny interfaces. Anything with a String method is a fmt dot Stringer, and fmt uses it when printing. Anything with Read is an io dot Reader: a file, a network connection, a string, a zip stream. Anything with Write is an io dot Writer. Because so many types fit these, you can plug them together like pipes. Your own types can join in just by adding the right method.')}
{gorun('stringer', """
package main

import (
	"fmt"
	"io"
	"os"
	"strings"
)

type Temp float64

func (t Temp) String() string {
	return fmt.Sprintf("%.1f°C", float64(t))
}

type Upper struct{ w io.Writer }

func (u Upper) Write(p []byte) (int, error) {
	return u.w.Write([]byte(strings.ToUpper(string(p))))
}

func main() {
	fmt.Println(Temp(36.6))

	r := strings.NewReader("hello from a reader\\n")
	io.Copy(Upper{w: os.Stdout}, r)

	var _ io.Writer = Upper{}
}
""", {12: 'Temp has String(), so fmt prints it nicely.',
      18: 'Upper is an io.Writer that wraps another Writer.',
      26: 'io.Copy reads from any Reader and writes to any Writer.',
      28: 'A compile time check that Upper satisfies io.Writer.'})}
{table(['Interface', 'Method', 'Who has it'], [
    ['error', '<code>Error() string</code>', 'every error value'],
    ['fmt.Stringer', '<code>String() string</code>', 'time.Duration, net.IP, your types'],
    ['io.Reader', '<code>Read(p []byte) (n int, err error)</code>', 'os.File, net.Conn, strings.Reader, http request body'],
    ['io.Writer', '<code>Write(p []byte) (n int, err error)</code>', 'os.Stdout, bytes.Buffer, http.ResponseWriter'],
    ['sort.Interface', '<code>Len, Less, Swap</code>', 'anything sort.Sort can sort'],
    ['http.Handler', '<code>ServeHTTP(w, r)</code>', 'every web handler']])}
{note('A common guideline is: accept interfaces, return concrete types. Functions that take an io.Reader work with files, network data and test strings alike.', 'tip')}
''', kw=['fmt.Stringer', 'io.Reader', 'io.Writer', 'io.Copy', 'error interface', 'accept interfaces return structs'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Define an interface and pass different types to one function.</p>',
        '<p>Type assertions, type switches, any, Stringer, Reader and Writer.</p>',
        '<p>Small interfaces defined where they are used, the typed nil trap, compile time checks, interface embedding such as io.ReadWriter.</p>',
        '<p>Method tables (itabs) and the cost of dynamic calls, devirtualisation by the compiler, and how interfaces enable mocks in tests.</p>')}
{grow('Use interfaces.', 'Design small ones.', 'Know their cost and traps.')}
{task('animals', 'e', 'Animals that speak', '<p>Make <code>Dog</code> and <code>Cat</code> fit <code>Speaker</code> so the program prints <code>Woof</code> then <code>Meow</code>.</p>', """
package main

import "fmt"

type Speaker interface {
	Speak() string
}

type Dog struct{}
type Cat struct{}

func main() {
	fmt.Println("add the methods")
}
""", """
package main

import "fmt"

type Speaker interface {
	Speak() string
}

type Dog struct{}
type Cat struct{}

func (Dog) Speak() string { return "Woof" }
func (Cat) Speak() string { return "Meow" }

func main() {
	for _, s := range []Speaker{Dog{}, Cat{}} {
		fmt.Println(s.Speak())
	}
}
""", 'Woof\nMeow\n', 'Give each type a Speak method, then loop over a []Speaker.')}
''', kw=['beginner', 'expert', 'speaker'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Interfaces</b> list methods. Any type with those methods fits, with no keyword.',
    '<b>Inside</b>: a type part and a value part. nil only when both are empty, so return plain nil errors.',
    '<b>Assertions</b>: v.(T) with comma ok, and type switches for several types. any accepts everything.',
    '<b>Everyday interfaces</b>: error, Stringer, io.Reader, io.Writer, http.Handler.',
    '<b>Design</b>: keep them small, accept interfaces, return concrete types.'],
    'Data 2.3: errors.')}
''', kw=['summary'])

K.quiz('e', 'How does a type implement an interface in Go?', ['implements keyword', 'By having all the methods', 'By embedding it', 'By registering it'], 1, 'Implicit.', 'Having the methods is enough.')
K.quiz('e', 'Which type does every value satisfy?', ['error', 'any', 'Stringer', 'object'], 1, 'No methods.', 'any is interface{} with no methods.')
K.quiz('e', 'What method makes a type an error?', ['String()', 'Error() string', 'Err()', 'Fail()'], 1, 'One method.', 'The error interface has Error() string.')
K.quiz('e', 'What does fmt use if your type has String() string?', ['Nothing', 'It prints the String() result', 'It panics', 'It prints the address'], 1, 'Stringer.', 'fmt checks for the Stringer interface.')
K.quiz('m', 'v holds "hi". What does n, ok := v.(int) give?', ['panic', '0 and false', '"hi" and true', 'compile error'], 1, 'comma ok.', 'A failed assertion with ok gives the zero value and false.')
K.quiz('m', 'And n := v.(int) without ok?', ['0', 'It panics', 'false', 'nil'], 1, 'No safety net.', 'interface conversion panic.')
K.quiz('m', 'A function returns a nil *MyErr as error. Is the result == nil?', ['Yes', 'No, the type part is set', 'Only on Linux', 'It panics'], 1, 'Typed nil.', 'Return a plain nil instead.')
K.quiz('m', 'What does io.Copy need?', ['Two files', 'A Writer and a Reader', 'Two strings', 'A channel'], 1, 'Interfaces.', 'Any Writer and any Reader.')
K.quiz('h', 'What does var _ io.Writer = Upper{} do?', ['Allocates a writer', 'Checks at compile time that Upper satisfies io.Writer', 'Nothing', 'Writes to stdout'], 1, 'Assertion trick.', 'Compilation fails if the method is missing.')
K.quiz('h', 'A method with a pointer receiver. Does T (not *T) satisfy the interface?', ['Yes', 'No, only *T has that method in its method set', 'Only if T is small', 'Only with any'], 1, 'Method sets.', 'The method set of T has only value receiver methods.')
K.quiz('x', 'Interview: why does Go prefer small interfaces defined by the user of a type?', ['Speed only', 'They are easy to satisfy and to mock, and avoid big shared contracts', 'They compile faster', 'Large ones are illegal'], 1, 'The bigger the interface, the weaker the abstraction.', 'A Go proverb.')

K.calc('e', 'Total area of Square{2} and Square{3}?', '13', 'Side squared.', ['4.', '9.', eq('4 + 9 = 13')], check=13)
K.calc('e', 'describe(21) doubles the int. What number does it print?', '42', 'x * 2.', ['x = 21.', '21 &times; 2.', eq('42')], check=42)
K.calc('m', 'Circle{1} plus Square{2} plus Square{3}, to 2 decimals?', '16.14', 'pi + 4 + 9.', ['pi &times; 1 &times; 1 = 3.14159.', '4 + 9 = 13.', eq('16.14')], check=16.14, tol=0.01)
K.calc('m', 'How many words does an interface value use on a 64 bit machine?', '2', 'Type and data.', ['One for the type (or method table).', 'One for the data pointer.', eq('2 words')], check=2)
K.calc('h', 'Bytes in an interface value on 64 bit?', '16', '2 words of 8.', ['Word = 8 bytes.', '2 words.', eq('16 bytes')], check=16)
K.calc('h', 'A type switch has cases int, string, []int, nil, default. describe(2.5) hits which case number (1 = int)?', '5', 'float64 is none of the first four.', ['Not int, string, []int or nil.', 'default is the 5th.', eq('case 5')], check=5)

K.must('Interfaces', 'A set of methods. Types satisfy them implicitly. Keep them small.')
K.must('Interface values', 'Type part plus data part. nil only if both are nil. Return a plain nil error.')
K.must('Getting the type back', 'v.(T) with comma ok, and switch x := v.(type). any accepts every type.')
K.must('Standard ones', 'error, fmt.Stringer, io.Reader, io.Writer, sort.Interface, http.Handler.')
K.must('Design', 'Accept interfaces, return structs. var _ I = (*T)(nil) checks at compile time.')

T = K.topic(
    slug='go-interfaces', topic='go-interfaces', step=(2, 'Types and behaviour', 'go-d2', 'Structs, pointers, methods, interfaces and errors.', 'Intermediate'),
    title='Interfaces', short='Interfaces', badge='2.2', minutes=50,
    lead='Write code that works with many types: implicit interfaces, what an interface value holds, the nil trap, type switches, any, and the io and fmt interfaces.',
    desc='Go interfaces, implicit implementation, interface value, dynamic type, nil interface, typed nil, type assertion, type switch, any, empty interface, fmt.Stringer, io.Reader, io.Writer, io.Copy, compile time interface check',
    summary='Interfaces, interface values, the nil trap, type switches and io interfaces.',
    keywords=['interface', 'any', 'type switch', 'Stringer', 'io.Reader'],
    recap='<p>An interface says what a value can do. Any type with the methods fits, and small interfaces like io.Reader let the whole library plug together.</p>',
    added='2026-12-03')
