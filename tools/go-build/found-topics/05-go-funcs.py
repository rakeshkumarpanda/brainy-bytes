# Foundations 2.3: functions, multiple results, named results, variadic functions, function values, closures, recursion,
# defer, panic and recover. Checked against the Go specification (function types, variadic parameters, defer statements:
# arguments are evaluated when the defer runs and calls run in last in first out order, handling panics with recover)
# and Effective Go (multiple return values, named result parameters, defer).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-funcs')
K = Kit()

K.lesson('basics', 'Writing a function', f'''
{talk('A function is a named block of code you can call again and again, like a recipe card. You give it inputs, called parameters, and it can hand back results. In Go the type comes after the name, so a function that adds two ints is written func add, open bracket, a and b int, close bracket, int. When two parameters in a row share a type, you write the type once. Every Go program starts in a function called main in the package main.')}
{gorun('funcs', """
package main

import "fmt"

func add(a, b int) int {
	return a + b
}

func greet(name string) {
	fmt.Println("Hello,", name)
}

func area(w, h float64) float64 {
	return w * h
}

func main() {
	total := add(2, 3)
	fmt.Println("2 + 3 =", total)
	greet("Asha")
	fmt.Println("room area:", area(4, 3.5))
}
""", {5: 'a and b share the type int, so it is written once. The result type comes after the brackets.',
      9: 'A function with no result just leaves the result type out.',
      18: 'Calling add jumps into it. Step through and watch the call stack grow and shrink.'})}
{table(['Part', 'Example', 'Meaning'], [
    ['Keyword', 'func', 'Starts every function'],
    ['Name', 'add', 'Capital first letter means other packages can use it'],
    ['Parameters', '(a, b int)', 'Inputs, each with a type after the name'],
    ['Result types', 'int or (int, error)', 'What comes back'],
    ['Body', '{ return a + b }', 'The work']])}
{note('Go passes arguments by value. The function gets a copy of each argument. To let a function change your variable, pass a pointer (Data section).', 'tip')}
''', kw=['function', 'func', 'parameters', 'return', 'pass by value', 'exported names'])

K.lesson('multi', 'Many results and errors', f'''
{talk('A Go function can return more than one value. This is used everywhere for errors: the function returns its answer and an error. If the error is nil, all went well. Think of a cash machine. It gives you money, or it gives you a slip that says why it could not. You always check the slip first. You can also give names to the results. Named results start at their zero value, and a bare return sends back whatever they hold.')}
{gorun('multi', """
package main

import (
	"errors"
	"fmt"
)

func divide(a, b int) (int, error) {
	if b == 0 {
		return 0, errors.New("cannot divide by zero")
	}
	return a / b, nil
}

func split(total int) (rupees, paise int) {
	rupees = total / 100
	paise = total % 100
	return
}

func main() {
	q, err := divide(10, 2)
	fmt.Println(q, err)
	if _, err := divide(1, 0); err != nil {
		fmt.Println("error:", err)
	}
	r, p := split(1999)
	fmt.Println(r, "rupees and", p, "paise")
}
""", {8: 'Two results: the answer and an error.',
      10: 'On failure, return a zero answer and a real error.',
      12: 'nil means no error.',
      15: 'Named results start at zero and act like local variables.',
      18: 'A bare return sends back rupees and paise as they are now.',
      24: 'The blank identifier _ drops a result you do not need.'})}
{note('Use bare returns only in short functions. In long ones they make it hard to see what is returned.', 'tip')}
''', kw=['multiple return values', 'error', 'nil', 'named results', 'bare return', 'blank identifier'])

K.lesson('variadic', 'Variadic functions and function values', f'''
{talk('A variadic function accepts any number of arguments of one type, like fmt dot Println does. You write three dots before the type of the last parameter, and inside the function it is a slice. If you already have a slice, add three dots after it when you call. Functions are also values in Go. You can store one in a variable, pass it to another function, or return it, just like a number.')}
{gorun('variadic', """
package main

import "fmt"

func sum(nums ...int) int {
	total := 0
	for _, n := range nums {
		total += n
	}
	return total
}

func apply(xs []int, f func(int) int) []int {
	out := []int{}
	for _, x := range xs {
		out = append(out, f(x))
	}
	return out
}

func main() {
	fmt.Println(sum(), sum(1, 2), sum(1, 2, 3, 4))
	bills := []int{120, 80, 300}
	fmt.Println("total:", sum(bills...))
	double := func(n int) int { return n * 2 }
	fmt.Println(apply(bills, double))
}
""", {5: '...int means any number of ints. Inside, nums is a []int.',
      13: 'f is a parameter whose type is a function from int to int.',
      22: 'sum() with no arguments gets an empty slice and returns 0.',
      24: 'bills... spreads the slice into the variadic parameter.',
      25: 'A function literal stored in a variable.'})}
''', kw=['variadic', '...', 'function values', 'higher order function', 'function literal', 'anonymous function'])

K.lesson('closures', 'Closures and recursion', f'''
{talk('A closure is a function that remembers the variables around where it was made. Think of a ticket counter that hands each visitor the next number. The counter keeps its own number between visitors, and nobody else can touch it. Recursion is a function calling itself on a smaller problem until it reaches a case it can answer directly, called the base case. Each call gets its own frame on the call stack, which you can watch grow and shrink below.')}
{gorun('closures', """
package main

import "fmt"

func counter() func() int {
	n := 0
	return func() int {
		n++
		return n
	}
}

func fact(n int) int {
	if n <= 1 {
		return 1
	}
	return n * fact(n-1)
}

func main() {
	next := counter()
	fmt.Println(next(), next(), next())
	other := counter()
	fmt.Println(other())
	fmt.Println("4! =", fact(4))
}
""", {6: 'n lives on after counter returns, because the closure still uses it.',
      7: 'The returned function captures n.',
      14: 'Base case: stops the recursion.',
      17: 'Recursive case: a smaller problem each time.',
      22: 'Each counter has its own n, so other starts again at 1.'})}
{deep('how deep can recursion go', '<p>Each goroutine starts with a small stack (a few kilobytes) that the runtime grows when needed, up to a limit of 1 GB on 64 bit systems by default. Very deep recursion ends in a fatal stack overflow error. For huge inputs, a loop is safer.</p>')}
''', kw=['closure', 'captured variable', 'recursion', 'base case', 'call stack', 'factorial'])

K.lesson('defer', 'defer, panic and recover', f'''
{talk('defer tells Go to run a call later, just before the function returns. It is used for clean up: close the file, unlock the lock, stop the timer, the same way you switch off the lights when you leave a room, however you leave. If you defer several calls, they run in reverse order, last in, first out. A panic is a serious run time error that stops normal running. While it travels up the stack, deferred calls still run, and a deferred function can call recover to stop the panic and carry on.')}
{viz('godefer')}
{gorun('defers', """
package main

import "fmt"

func safeDivide(a, b int) (q int, err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("recovered: %v", r)
		}
	}()
	q = a / b
	return
}

func main() {
	defer fmt.Println("3: deferred first, runs last")
	defer fmt.Println("2: deferred second")
	x := 1
	defer fmt.Println("1: x was", x)
	x = 99
	fmt.Println(safeDivide(10, 2))
	fmt.Println(safeDivide(1, 0))
	fmt.Println("main body ends, x is", x)
}
""", {6: 'A deferred closure can still change the named result err.',
      7: 'recover returns the panic value, or nil when there is no panic.',
      11: 'Dividing by zero panics with a runtime error.',
      19: 'The argument x is worked out now, so this prints 1, not 99.',
      22: 'The panic was turned into an ordinary error.'})}
{table(['Rule', 'What it means'], [
    ['Last in, first out', 'The newest defer runs first'],
    ['Arguments now, call later', 'defer f(x) copies x at the defer line'],
    ['Runs on panic too', 'Clean up still happens'],
    ['recover only in a deferred call', 'Anywhere else it returns nil']])}
{note('Use errors for things that can go wrong normally, like a missing file. Keep panic for real bugs or impossible states.', 'warn')}
''', kw=['defer', 'panic', 'recover', 'LIFO', 'cleanup', 'runtime error'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Write functions with parameters and results, and call them.</p>',
        '<p>Return (value, error), use variadic parameters, pass functions as values, write closures.</p>',
        '<p>defer for clean up, recover at boundaries such as an HTTP handler, know that arguments of defer are evaluated early.</p>',
        '<p>Escape analysis decides if a captured variable lives on the heap, inlining of small functions, and the cost of defer (almost free since Go 1.14 open coded defers).</p>')}
{grow('Write and call functions.', 'Handle errors and closures.', 'Reason about stacks, defer and panics.')}
{task('minmax', 'e', 'Smallest and largest', '<p>Write <code>minMax(nums ...int) (int, int)</code> that returns the smallest and largest number. Print <code>2 9</code> for 4, 9, 2, 7.</p>', """
package main

import "fmt"

func minMax(nums ...int) (int, int) {
	return 0, 0
}

func main() {
	lo, hi := minMax(4, 9, 2, 7)
	fmt.Println(lo, hi)
}
""", """
package main

import "fmt"

func minMax(nums ...int) (int, int) {
	lo, hi := nums[0], nums[0]
	for _, n := range nums[1:] {
		if n < lo {
			lo = n
		}
		if n > hi {
			hi = n
		}
	}
	return lo, hi
}

func main() {
	lo, hi := minMax(4, 9, 2, 7)
	fmt.Println(lo, hi)
}
""", '2 9\n', 'Start both at the first number, then compare the rest.')}
''', kw=['beginner', 'expert', 'min max'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Functions</b>: func name(params) results { body }. Arguments are copied.',
    '<b>Many results</b>: return (value, error) and check err != nil. Named results start at zero.',
    '<b>Variadic</b>: ...T collects arguments into a slice. Spread a slice with s...',
    '<b>Function values and closures</b>: functions can be stored, passed and returned, and closures remember outer variables.',
    '<b>defer, panic, recover</b>: deferred calls run last in first out, even during a panic. recover works only inside a deferred call.'],
    'Foundations 2.4: packages, modules and go.mod.')}
''', kw=['summary'])

K.quiz('e', 'Where does the type go in a Go parameter list?', ['Before the name', 'After the name', 'Nowhere', 'In a comment'], 1, 'a int', 'Go writes name then type.')
K.quiz('e', 'What does a Go function usually return to report failure?', ['-1', 'An error as the last result', 'It prints and exits', 'A boolean only'], 1, '(value, error)', 'The last result is an error, nil on success.')
K.quiz('e', 'Inside func f(nums ...int), what type is nums?', ['int', '[]int', 'map[int]int', 'array of 10 ints'], 1, 'A slice.', 'Variadic parameters arrive as a slice.')
K.quiz('e', 'Three defers A, B, C in that order. Which runs first?', ['A', 'C', 'B', 'They run at the same time'], 1, 'Last in, first out.', 'The newest defer runs first.')
K.quiz('m', 'x := 1, then defer fmt.Println(x), then x = 5. What is printed?', ['5', '1', '0', 'Nothing'], 1, 'Arguments are evaluated at the defer.', 'The value 1 was copied when defer ran.')
K.quiz('m', 'How do you pass a slice s to func sum(nums ...int)?', ['sum(s)', 'sum(s...)', 'sum(...s)', 'sum(*s)'], 1, 'Three dots after.', 's... spreads the slice.')
K.quiz('m', 'What does a closure keep?', ['A copy of the code only', 'The variables it uses from where it was made', 'Nothing', 'Only constants'], 1, 'Captured variables.', 'They stay alive while the closure exists.')
K.quiz('m', 'Where does recover stop a panic?', ['Anywhere', 'Only when called inside a deferred function', 'Only in main', 'Only in init'], 1, 'Deferred calls.', 'Outside a deferred call it returns nil.')
K.quiz('h', 'A function has named result err and a deferred closure sets err. What does the caller see?', ['The old err', 'The value set by the closure', 'Always nil', 'A compile error'], 1, 'Defers run before the function really returns.', 'Deferred closures can change named results.')
K.quiz('h', 'Are Go arguments passed by value or by reference?', ['By reference', 'By value, always a copy', 'Depends on the size', 'Strings by reference'], 1, 'Copies.', 'Everything is copied. A pointer copy still points to the same thing.')
K.quiz('x', 'Interview: when should you use panic instead of returning an error?', ['For every error', 'For bugs and impossible states, not for expected failures', 'Never', 'For network errors'], 1, 'Errors are values.', 'Expected failures return errors. Panic marks programmer mistakes.')

K.calc('e', 'What does sum(1, 2, 3, 4) return?', '10', 'Add them.', ['1 + 2 = 3.', '3 + 3 = 6.', eq('6 + 4 = 10')], check=10)
K.calc('e', 'A counter closure is called 3 times. A second counter is made and called once. What does that last call return?', '1', 'Each counter has its own n.', ['The first counter reached 3.', 'The new counter starts at 0.', eq('0 + 1 = 1')], check=1)
K.calc('m', 'What is fact(5)?', '120', 'Multiply down to 1.', ['5 &times; 4 = 20.', '20 &times; 3 = 60.', '60 &times; 2 = 120.', eq('120 &times; 1 = 120')], check=120)
K.calc('m', 'How many frames for fact are on the stack at the deepest point of fact(5)?', '5', 'Calls for 5, 4, 3, 2 and 1.', ['fact(5) calls fact(4).', 'This continues down to fact(1), the base case.', eq('5 frames')], check=5)
K.calc('h', 'split(1999) returns rupees and paise. What is rupees &times; 100 + paise?', '1999', 'Integer division and remainder.', ['1999 / 100 = 19.', '1999 % 100 = 99.', eq('19 &times; 100 + 99 = 1999')], check=1999)
K.calc('h', 'Defers A, B, C, D are pushed in order. In which position (1 = first) does B run?', '3', 'Reverse order.', ['Run order: D, C, B, A.', 'D is 1, C is 2.', eq('B runs 3rd')], check=3)

K.must('Functions', 'func name(a, b int) (int, error). Types after names. Arguments are copied.')
K.must('Errors', 'Return the error last and check if err != nil at once. nil means success.')
K.must('Variadic', '...T gives a slice. Pass a slice with s...')
K.must('Closures', 'Functions are values. A closure keeps the variables it uses alive.')
K.must('defer', 'Runs at return, newest first, also during a panic. Arguments are evaluated at the defer line. recover only works in a deferred call.')

T = K.topic(
    slug='go-funcs', topic='go-funcs', step=(2, 'The building blocks', 'go-f2', 'Variables, types, control flow, functions, packages and modules.', 'Beginner'),
    title='Functions, closures and defer', short='Functions', badge='2.3', minutes=50,
    lead='Write functions that return a value and an error, accept any number of arguments, remember state as closures, and clean up with defer.',
    desc='Go functions, parameters, multiple return values, error, named results, variadic functions, function values, closures, recursion, defer, panic, recover',
    summary='Functions, many results, variadic, closures, recursion, defer, panic and recover.',
    keywords=['function', 'closure', 'defer', 'panic', 'variadic'],
    recap='<p>Go functions return their errors as values, can hold state as closures, and use defer so clean up always happens.</p>',
    added='2026-12-03')
