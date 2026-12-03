# Foundations 2.1: variables, types, constants and zero values. Checked against the Go specification (go.dev/ref/spec:
# variable declarations, short variable declarations, zero values, numeric types, constants, iota, conversions),
# Effective Go and the Go tour (basics). int is 64 bits on 64 bit platforms. Integer overflow wraps around for
# unsigned and two's complement signed values at run time, while constant overflow is a compile error.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-basics')
K = Kit()

K.lesson('vars', 'Variables: boxes with a name and a type', f'''
{talk('A variable is a named box in memory that holds a value. In Go every box has a type, like int for whole numbers or string for text, and the type never changes. You can make a variable in two ways. The long way is var, followed by the name and the type. The short way, used inside functions, is the walrus looking colon equals, which makes the variable and works out the type from the value.')}
{wwh('A variable is a name for a place in memory that holds one value of one fixed type.',
     'Programs need to remember things: a price, a name, a score. The type tells Go how much memory to use and which operations are allowed.',
     'var x int = 5, or var x = 5, or x := 5 inside a function. Go picks the type from the value when you leave it out.')}
{gorun('vars', """
package main

import "fmt"

var appName = "Brainy Bytes"

func main() {
	var age int = 12
	var price float64
	city := "Pune"
	a, b := 3, 4
	a, b = b, a
	fmt.Println(appName, age, price, city)
	fmt.Println("swapped:", a, b)
	fmt.Printf("%T %T %T\\n", age, price, city)
}
""", {5: 'A package level variable. := is not allowed outside functions, so var is used.',
      8: 'The long form: name, type and value.',
      9: 'No value given, so price gets the zero value of float64, which is 0.',
      10: 'The short form. Go sees a string value and makes city a string.',
      11: 'Two variables in one line.',
      12: 'Swap without a temporary variable. Go works out the right side first, then assigns.',
      15: 'Printf with %T prints the type of each value.'})}
{versus('Three ways to declare', ['Form', 'Where allowed', 'When to use'], [
    ['var x int', 'Anywhere', 'You want the zero value first'],
    ['var x = 5', 'Anywhere', 'Package level variables'],
    ['x := 5', 'Inside functions only', 'Most local variables']], 'Inside functions, := is the everyday choice.')}
''', kw=['var', 'short variable declaration', ':=', 'type inference', 'swap', 'Printf %T'])

K.lesson('zero', 'Zero values: no garbage, ever', f'''
{talk('In some languages a new variable holds whatever rubbish was left in memory. Go never does that. Every type has a zero value that Go fills in for you: 0 for numbers, false for bool, the empty string for string, and nil for pointers, slices, maps, channels, functions and interfaces. Good Go code is designed so that the zero value is already useful. For example, an empty strings.Builder or a sync.Mutex can be used straight away without any setup.')}
{viz('gozero')}
{table(['Type', 'Zero value', 'Example'], [
    ['int, float64, and all numbers', '0', 'var n int'],
    ['bool', 'false', 'var ok bool'],
    ['string', '"" (empty)', 'var s string'],
    ['pointer, slice, map, channel, func, interface', 'nil', 'var m map[string]int'],
    ['struct', 'every field at its zero value', 'var p Point is {{0 0}}'],
    ['array', 'every element at its zero value', 'var a [3]int is [0 0 0]']])}
{note('A nil slice can be appended to and ranged over safely. A nil map can be read, but writing to it panics. Make maps with make or a literal before writing.', 'warn')}
''', kw=['zero value', 'nil', 'default value', 'empty string', 'false'])

K.lesson('types', 'The basic types', f'''
{talk('Go has a small set of basic types. Whole numbers are int, plus sized versions like int8, int32 and int64, and unsigned ones like uint8. Decimal numbers are float64, and float32 when memory matters. Text is string, made of bytes in UTF-8. A single character is a rune, which is just an int32 holding a Unicode code point. A byte is a uint8. And bool is true or false. Pick int and float64 unless you have a clear reason to pick another size.')}
{table(['Type', 'Size', 'Range or meaning'], [
    ['int, uint', '64 bits on 64 bit computers', 'The default whole number type'],
    ['int8, int16, int32, int64', '1, 2, 4, 8 bytes', 'int8 is -128 to 127'],
    ['uint8 (byte), uint16, uint32, uint64', '1, 2, 4, 8 bytes', 'uint8 is 0 to 255'],
    ['float32, float64', '4, 8 bytes', 'About 7 and 15 decimal digits'],
    ['complex64, complex128', '8, 16 bytes', 'Complex numbers'],
    ['bool', '1 byte', 'true or false'],
    ['string', '16 byte header', 'Read only bytes, usually UTF-8 text'],
    ['rune', '4 bytes', 'Same as int32, one Unicode code point']])}
{fx('Range of a signed n bit integer', '-2<sup>n-1</sup> to 2<sup>n-1</sup> - 1', 'int8: -128 to 127. int32: about plus or minus 2.1 billion.', key=True)}
{fx('Range of an unsigned n bit integer', '0 to 2<sup>n</sup> - 1', 'uint8: 0 to 255.', key=True)}
{gorun('limits', """
package main

import (
	"fmt"
	"math"
)

func main() {
	fmt.Println("int8:", math.MinInt8, "to", math.MaxInt8)
	fmt.Println("uint8:", 0, "to", math.MaxUint8)
	fmt.Println("int64 max:", math.MaxInt64)
	var small int8 = 127
	small++
	fmt.Println("127 + 1 in an int8 wraps to", small)
	fmt.Println(0.1+0.2 == 0.3, math.Abs(0.1+0.2-0.3) < 1e-9)
}
""", {9: 'The math package has constants for the limits of every integer type.',
      13: 'small++ adds one. 127 is already the biggest int8.',
      14: 'At run time Go wraps around: 127 + 1 becomes -128. Go does not stop with an error.',
      15: 'Floating point numbers cannot store 0.1 exactly, so compare with a small tolerance.'})}
''', kw=['int', 'int64', 'uint8', 'byte', 'rune', 'float64', 'bool', 'string', 'overflow', 'floating point'])

K.lesson('conv', 'Conversions: Go never changes a type for you', f'''
{talk('Go never mixes types quietly. If you have an int and a float64, you cannot add them until you convert one of them yourself, by writing the type name like a function: float64 of n. This feels strict at first, but it prevents a whole family of bugs where numbers are rounded or cut without anyone noticing. Converting a float to an int cuts off the decimal part. Turning numbers into text and back uses the strconv package.')}
{gorun('conv', """
package main

import (
	"fmt"
	"strconv"
)

func main() {
	items := 7
	price := 12.5
	total := float64(items) * price
	fmt.Println("total:", total)
	x := 9.99
	fmt.Println("cut off:", int(x))
	s := strconv.Itoa(items) + " items"
	fmt.Println(s)
	n, err := strconv.Atoi("42")
	fmt.Println(n+1, err)
	_, err = strconv.Atoi("forty")
	fmt.Println("error:", err)
}
""", {11: 'float64(items) makes a float64 copy of items, so it can be multiplied by price.',
      14: 'int(x) drops the decimals and gives 9. It does not round. int(9.99) written with a constant would not even compile, because the constant does not fit an int exactly.',
      15: 'strconv.Itoa turns an int into its text form.',
      17: 'strconv.Atoi turns text into an int and also returns an error value.',
      19: 'Text that is not a number gives a non nil error. Always check it.'})}
{note('string(65) is "A", not "65", because it treats 65 as a Unicode code point. Use strconv.Itoa(65) to get "65". go vet warns about string(int).', 'warn')}
''', kw=['type conversion', 'float64()', 'int()', 'strconv', 'Itoa', 'Atoi', 'string(int)'])

K.lesson('const', 'Constants and iota', f'''
{talk('A constant is a value fixed when the program is compiled, like the number of days in a week. Go constants can be untyped, which means they take the type that fits where you use them, and they are worked out with very high precision. iota is a counter that starts at 0 in each const block and goes up by one on every line. It is the Go way of making enums, such as the days of the week or log levels.')}
{gorun('iota', """
package main

import "fmt"

const Pi = 3.14159

type Level int

const (
	Debug Level = iota
	Info
	Warn
	Error
)

const (
	_  = iota
	KB = 1 << (10 * iota)
	MB
	GB
)

func main() {
	fmt.Println(Pi * 2)
	fmt.Println(Debug, Info, Warn, Error)
	fmt.Println(KB, MB, GB)
}
""", {5: 'An untyped constant. It becomes float64 where a float64 is needed.',
      7: 'A new type based on int, used for log levels.',
      10: 'iota is 0 on the first line of the block.',
      11: 'A line with no value repeats the line above with iota one higher, so Info is 1.',
      17: 'The blank identifier skips iota 0.',
      18: '1 shifted left by 10 times iota. iota is 1 here, so KB = 1024.',
      19: 'MB repeats the expression with iota 2: 1 shifted by 20 = 1048576.'})}
{fx('iota in a const block', 'first line 0, then 1, 2, 3 ...', 'It restarts at 0 in every new const block.', key=True)}
''', kw=['const', 'iota', 'enum', 'untyped constant', 'bit shift', 'KB MB GB'])

K.lesson('names', 'Names, scope and exported identifiers', f'''
{talk('Go has a simple rule for who can see a name. If it starts with a capital letter, like Println, it is exported and other packages can use it. If it starts with a small letter, like count, only code in the same package can use it. There are no public or private keywords. Scope is about where a name is visible: a variable made inside a function or a block disappears when the block ends. A name in an inner block can shadow, which means hide, a name from outside.')}
{gorun('scope', """
package main

import "fmt"

var count = 10

func main() {
	fmt.Println("package count:", count)
	count := 1
	if true {
		count := 2
		fmt.Println("inner block:", count)
	}
	fmt.Println("main's count:", count)
}
""", {5: 'Visible everywhere in this package. Lower case, so not exported.',
      9: 'A new variable called count that hides the package one inside main. This is shadowing.',
      11: 'Another new count, only inside the if block.',
      14: 'Back in main, the inner count is gone, so this is 1.'})}
{note('Shadowing with := is a classic bug, especially with err. The tool go vet with the shadow analyzer, and linters like golangci-lint, can warn you.', 'warn')}
''', kw=['exported', 'capital letter', 'scope', 'shadowing', 'block', 'package level'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>A variable is a labelled box. Its type says what fits inside.</p>',
        '<p>var and :=, zero values, basic types, conversions, constants and iota.</p>',
        '<p>Untyped constants with arbitrary precision, defined types, overflow behaviour, choosing sizes for memory.</p>',
        '<p>How types are laid out in memory with alignment and padding, and how the compiler treats constants and escape analysis.</p>')}
{grow('Make variables and print them.', 'Pick the right type every time.', 'Reason about memory layout.')}
{task('temp', 'e', 'Convert temperatures', '<p>Convert 37 degrees Celsius to Fahrenheit with F = C times 9 / 5 + 32, using float64, and print it with one decimal place using <code>%.1f</code>.</p>', """
package main

import "fmt"

func main() {
	c := 37
	f := c * 9 / 5 + 32
	fmt.Println(f)
}
""", """
package main

import "fmt"

func main() {
	c := 37.0
	f := c*9/5 + 32
	fmt.Printf("%.1f\\n", f)
}
""", '98.6\n', 'With ints, 37 times 9 / 5 cuts off the decimals. Make c a float64.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Declare</b> with var (anywhere) or := (inside functions). The type is fixed for life.',
    '<b>Zero values</b>: 0, false, "" and nil. Never garbage.',
    '<b>Types</b>: int and float64 by default, sized ints, byte is uint8, rune is int32, string is read only bytes.',
    '<b>Conversions</b> are always written by you: float64(n), int(x), strconv.Itoa and Atoi.',
    '<b>Constants</b> are fixed at compile time. iota counts 0, 1, 2 in a const block. Capital letters export names.'],
    'Foundations 2.2: operators, if, for and switch.')}
''', kw=['summary'])

K.quiz('e', 'What is the zero value of a string?', ['nil', 'the empty string ""', '"0"', 'space'], 1, 'Text with nothing in it.', 'Strings start empty, never nil.')
K.quiz('e', 'Where can you use := ?', ['Anywhere', 'Only inside functions', 'Only at package level', 'Only in loops'], 1, 'Short form.', 'Package level declarations need var.')
K.quiz('e', 'What type is x after x := 3.5 ?', ['int', 'float64', 'float32', 'string'], 1, 'Decimal literal.', 'Untyped float constants default to float64.')
K.quiz('e', 'Which name is exported from its package?', ['total', 'Total', '_total', 'tOTAL'], 1, 'Capital first letter.', 'Names starting with an upper case letter are exported.')
K.quiz('m', 'x := 9.99. What does int(x) give?', ['10', '9', '9.99', 'compile error'], 1, 'It cuts.', 'Converting float to int drops the fraction.')
K.quiz('m', 'What is rune an alias for?', ['uint8', 'int32', 'int64', 'string'], 1, 'Unicode code point.', 'rune is int32, byte is uint8.')
K.quiz('m', 'In const ( A = iota B C ) what is C?', ['0', '1', '2', '3'], 2, 'Counts lines.', 'A 0, B 1, C 2.')
K.quiz('m', 'Writing to a nil map does what?', ['Creates it', 'Panics', 'Does nothing', 'Compile error'], 1, 'Reading is fine.', 'assignment to entry in nil map panics.')
K.quiz('h', 'var x int8 = 127, then x++. What is x?', ['128', '-128', '127', 'panic'], 1, 'Two’s complement.', 'Signed integers wrap around at run time.')
K.quiz('h', 'Why does var b byte = 300 fail to compile?', ['byte is text', 'The constant 300 overflows byte (0 to 255)', 'Bytes need make', 'It does compile'], 1, 'Constant overflow.', 'Constant overflow is a compile error, unlike run time overflow.')
K.quiz('h', 'What does string(65) give?', ['"65"', '"A"', 'error', '65'], 1, 'Code point.', 'It converts a code point. Use strconv.Itoa for "65".')
K.quiz('x', 'Interview: why does Go make you write conversions between int and float64?', ['For speed only', 'To avoid silent rounding and truncation bugs, the type of every expression is always clear', 'Because floats are slow', 'Historical accident'], 1, 'Explicit is safer.', 'No implicit numeric conversion means no hidden data loss.')

K.calc('e', 'How many values can a uint8 hold?', '256', '2 to the power 8.', ['8 bits.', '2<sup>8</sup>.', eq('256 values, 0 to 255')], check=256)
K.calc('e', 'What is the largest int16?', '32767', '2 to the 15 minus 1.', ['16 bits, one for the sign.', '2<sup>15</sup> = 32768.', eq('32768 - 1 = 32767')], check=32767)
K.calc('m', 'How many bytes do 1000 float64 values take?', '8000', '8 bytes each.', ['float64 is 8 bytes.', '1000 values.', eq('8000 bytes')], check=8000)
K.calc('m', 'With KB = 1 << 10, what is 1 << 20 divided by KB?', '1024', 'Subtract the exponents.', ['1 << 20 = 1048576.', 'KB = 1024.', eq('1048576 / 1024 = 1024')], check=1024)
K.calc('h', 'An int8 holds 120. You add 10 at run time. What does it hold?', '-126', 'Wrap at 128.', ['120 + 10 = 130.', '130 is past 127, wrap by 256.', eq('130 - 256 = -126')], check=-126)
K.calc('h', 'C = 37 as an int. F = C * 9 / 5 + 32 with integer maths. What is F?', '98', 'Integer division cuts.', ['37 &times; 9 = 333.', '333 / 5 = 66 (cut).', eq('66 + 32 = 98')], check=98)

K.must('Declare', 'var name type = value anywhere, name := value inside functions. Types never change.')
K.must('Zero values', 'Numbers 0, bool false, string "", pointers, slices, maps, channels, funcs and interfaces nil.')
K.must('Types', 'int and float64 by default. byte = uint8, rune = int32. Signed n bit range is -2^(n-1) to 2^(n-1) - 1.')
K.must('Conversions', 'Always explicit: float64(n), int(x) truncates, strconv.Itoa and Atoi for text. string(65) is "A".')
K.must('Constants', 'Fixed at compile time, can be untyped, iota counts from 0 per const block. Capital letter means exported.')

T = K.topic(
    slug='go-basics', topic='go-basics', step=(2, 'The building blocks', 'go-f2', 'Variables, types, control flow, functions, packages and modules.', 'Beginner'),
    title='Variables, types, constants and zero values', short='Variables and types', badge='2.1', minutes=50,
    lead='Make variables with var and :=, learn every basic type and its zero value, convert between types safely, and build enums with const and iota.',
    desc='Go variables, var, short variable declaration, zero value, int, float64, byte, rune, string, bool, conversion, strconv, Itoa, Atoi, constants, iota, exported names, scope, shadowing, overflow',
    summary='var and :=, zero values, basic types, conversions, constants and iota.',
    keywords=['variables', 'zero value', 'types', 'iota', 'conversion'],
    recap='<p>Every Go variable has one type for life and starts at its zero value. Conversions are always written out, and constants with iota make clean enums.</p>',
    added='2026-12-03')
