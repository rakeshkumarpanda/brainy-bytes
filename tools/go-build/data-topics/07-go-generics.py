# Data 3.1: generics. Checked against the Go specification (type parameter declarations, type constraints, type sets,
# the ~ underlying type form, comparable, type inference), the cmp package docs (Ordered), the Go blog "An Introduction
# To Generics", the Go 1.27 release notes and the Go blog "Generic Methods" (26 August 2026): methods may declare their
# own type parameters, interface methods may not, and a generic method never implements an interface method.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-generics')
K = Kit()

K.lesson('why', 'Why generics', f'''
{talk('Before generics, if you wanted a Max function for ints and another for float64s and another for strings, you wrote it three times, or used any and lost type checking. Generics, added in Go 1.18, let you write the function once with a type parameter, a placeholder for a type written in square brackets. It is like a cookie cutter: one shape, and you choose the dough each time. The compiler still checks every call, so mistakes are caught before the program runs.')}
{gorun('max', """
package main

import (
	"cmp"
	"fmt"
)

func Max[T cmp.Ordered](a, b T) T {
	if a > b {
		return a
	}
	return b
}

func Sum[T int | float64](xs []T) T {
	var total T
	for _, x := range xs {
		total += x
	}
	return total
}

func main() {
	x, y := 2.5, 1.5
	fmt.Println(Max(3, 7), Max(x, y), Max("kiwi", "apple"))
	fmt.Println(Sum([]int{1, 2, 3}), Sum([]float64{0.5, 0.25}))
	fmt.Println(Max[float64](3, 4.5))
}
""", {8: 'T is a type parameter. cmp.Ordered says T must support < and >.',
      15: 'A constraint can list the allowed types directly with |.',
      16: 'var total T starts at the zero value of whatever T is.',
      24: 'Go infers T from the arguments: int, float64, then string.',
      26: 'You can also write the type argument yourself.'})}
''', kw=['generics', 'type parameter', 'Go 1.18', 'cmp.Ordered', 'type inference', 'type argument'])

K.lesson('constraints', 'Constraints and type sets', f'''
{talk('A constraint is an interface that describes which types a type parameter may be. any allows every type. comparable allows types you can compare with equals, which is what map keys need. cmp dot Ordered allows numbers and strings. A tilde before a type means any type whose underlying type is that one, so a type Celsius based on float64 is allowed by tilde float64. Pick different types in the animation and see which ones the compiler accepts.')}
{viz('gogen')}
{gorun('constraints', """
package main

import "fmt"

type Number interface {
	~int | ~int64 | ~float64
}

type Celsius float64

func Average[T Number](xs []T) T {
	var sum, count T
	for _, x := range xs {
		sum += x
		count++
	}
	return sum / count
}

func IndexOf[T comparable](xs []T, v T) int {
	for i, x := range xs {
		if x == v {
			return i
		}
	}
	return -1
}

func main() {
	week := []Celsius{30, 32, 31, 35}
	fmt.Println(Average(week))
	fmt.Println(IndexOf([]string{"a", "b", "c"}, "c"))
}
""", {5: 'A constraint interface with a type set. ~ means "underlying type is".',
      9: 'Celsius has underlying type float64, so it is a Number.',
      17: 'count has type T too, so sum / count is allowed. T(len(xs)) would also work.',
      19: 'comparable allows == and !=.',
      29: 'Average returns a Celsius, not a plain float64.'})}
{table(['Constraint', 'Allows', 'From'], [
    ['<code>any</code>', 'every type', 'built in'],
    ['<code>comparable</code>', 'types that work with == and !=', 'built in'],
    ['<code>cmp.Ordered</code>', 'integers, floats and strings (with ~)', 'cmp package (Go 1.21)'],
    ['<code>~int | ~float64</code>', 'those underlying types', 'your own interface'],
    ['<code>interface{{ String() string }}</code>', 'types with that method', 'your own interface']])}
''', kw=['constraint', 'type set', '~', 'underlying type', 'comparable', 'any', 'union'])

K.lesson('types', 'Generic types', f'''
{talk('Types can have type parameters too. A Stack of T works for a stack of ints, a stack of strings, or a stack of anything, while staying fully typed. When you use the type you say which T you want, like Stack of int. Methods on a generic type use the same T. The standard library has generic helpers in slices, maps, cmp and sync, such as sync dot OnceValue and atomic dot Pointer.')}
{gorun('stack', """
package main

import "fmt"

type Stack[T any] struct {
	items []T
}

func (s *Stack[T]) Push(v T) {
	s.items = append(s.items, v)
}

func (s *Stack[T]) Pop() (T, bool) {
	var zero T
	if len(s.items) == 0 {
		return zero, false
	}
	v := s.items[len(s.items)-1]
	s.items = s.items[:len(s.items)-1]
	return v, true
}

type Pair[K comparable, V any] struct {
	Key K
	Val V
}

func main() {
	var s Stack[string]
	s.Push("plate 1")
	s.Push("plate 2")
	top, _ := s.Pop()
	fmt.Println(top, len(s.items))

	p := Pair[string, int]{"age", 9}
	fmt.Println(p.Key, p.Val)
}
""", {5: 'A generic type: one Stack definition for every element type.',
      9: 'Methods name the type as Stack[T].',
      14: 'Returning the zero value of T when the stack is empty.',
      23: 'Two type parameters, each with its own constraint.',
      29: 'Stack[string] fixes T to string.'})}
''', kw=['generic type', 'generic struct', 'Stack', 'Pair', 'zero value of T'])

K.lesson('methods127', 'Generic methods (Go 1.27)', f'''
{talk('Until Go 1.27 a method could only use the type parameters of its type. You could not write a Map method on a List of T that turns it into a List of some other type U. Go 1.27, released in August 2026, allows a method to declare its own type parameters. There is one rule to remember: interfaces cannot declare generic methods, so a generic method never counts towards satisfying an interface. The browser runner on this site does not support this new feature yet, so the output below comes from real Go 1.27.')}
{gorun('genmethod', """
package main

import (
	"fmt"
	"strings"
)

type List[T any] struct {
	items []T
}

func (l *List[T]) Push(v T) {
	l.items = append(l.items, v)
}

func (l *List[T]) Map[U any](f func(T) U) *List[U] {
	out := &List[U]{}
	for _, v := range l.items {
		out.Push(f(v))
	}
	return out
}

func main() {
	names := &List[string]{}
	names.Push("asha")
	names.Push("ravi")
	lengths := names.Map(func(s string) int { return len(s) })
	upper := names.Map(strings.ToUpper)
	fmt.Println(lengths.items, upper.items)
}
""", {16: 'Go 1.27: the method Map declares its own type parameter U.',
      28: 'U is inferred as int from the function passed in.',
      29: 'Here U is string.'})}
{note('Your go.mod needs go 1.27 or newer to use generic methods.', 'tip')}
''', kw=['generic methods', 'Go 1.27', 'method type parameters', 'Map method'])

K.lesson('when', 'When to use generics', f'''
{talk('Generics are great for containers like stacks, queues, sets and trees, and for helpers that work on slices and maps of any type. They are not a replacement for interfaces. If what changes is the behaviour, such as different shapes computing their area differently, an interface is the right tool. A simple rule from the Go team: write the code with concrete types first, and reach for a type parameter when you find yourself writing the same code a second time for another type.')}
{versus('Generics against interfaces', ['Question', 'Generics', 'Interfaces'], [
    ['What varies', 'The type of the data', 'The behaviour (methods)'],
    ['Checked', 'At compile time per call', 'At compile time, dispatched at run time'],
    ['Good for', 'Containers, slice and map helpers, Max, Map, Filter', 'Plugins, io.Reader, http.Handler, mocks'],
    ['Cost', 'Code may be specialised per type shape', 'A small indirect call']], 'Use generics for the same algorithm on many types. Use interfaces for many behaviours behind one method set.')}
{deep('how Go compiles generics', '<p>Go uses a mix called GC shape stenciling with dictionaries. Types with the same memory shape, for example all pointer types, share one compiled copy, and a hidden dictionary passes the type details. This keeps binaries small, at a small speed cost compared with fully specialised code.</p>')}
''', kw=['when to use generics', 'generics versus interfaces', 'GC shape stenciling', 'dictionaries'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Call generic functions such as slices.Max and Max[T].</p>',
        '<p>Write functions and types with type parameters and constraints like any, comparable and cmp.Ordered.</p>',
        '<p>Type sets with ~, constraint interfaces, inference rules, generic methods in Go 1.27.</p>',
        '<p>Performance of shape stenciling, avoiding over abstraction, and designing generic library APIs that stay readable.</p>')}
{grow('Use generic helpers.', 'Write generic code.', 'Know when not to.')}
{task('filter', 'm', 'A generic Filter', '<p>Write <code>Filter[T any](xs []T, keep func(T) bool) []T</code>. The program should print <code>[2 4]</code> and <code>[go]</code>.</p>', """
package main

import "fmt"

func main() {
	fmt.Println("write Filter")
}
""", """
package main

import "fmt"

func Filter[T any](xs []T, keep func(T) bool) []T {
	var out []T
	for _, x := range xs {
		if keep(x) {
			out = append(out, x)
		}
	}
	return out
}

func main() {
	fmt.Println(Filter([]int{1, 2, 3, 4}, func(n int) bool { return n%2 == 0 }))
	fmt.Println(Filter([]string{"go", "rust", "java"}, func(s string) bool { return len(s) == 2 }))
}
""", '[2 4]\n[go]\n', 'Loop, call keep, append the ones it accepts.')}
''', kw=['beginner', 'expert', 'Filter'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Type parameters</b> in square brackets let one function or type work for many types, checked at compile time.',
    '<b>Constraints</b>: any, comparable, cmp.Ordered, unions with |, and ~ for underlying types.',
    '<b>Inference</b> usually finds T from the arguments. You can still write Max[float64](...).',
    '<b>Generic types</b> such as Stack[T] and Pair[K, V]. Go 1.27 adds generic methods, which never satisfy interfaces.',
    '<b>Choose</b> generics when the data type varies, interfaces when the behaviour varies.'],
    'Data 3.2: iterators and range over functions.')}
''', kw=['summary'])

K.quiz('e', 'Which Go version added generics?', ['Go 1.11', 'Go 1.18', 'Go 1.21', 'Go 1.0'], 1, '2022.', 'Go 1.18 added type parameters.')
K.quiz('e', 'Where are type parameters written?', ['In round brackets', 'In square brackets after the name', 'In angle brackets', 'In a comment'], 1, 'Square brackets.', 'func Max[T cmp.Ordered](a, b T) T.')
K.quiz('e', 'Which constraint allows every type?', ['comparable', 'any', 'cmp.Ordered', 'Number'], 1, 'Anything.', 'any is the widest.')
K.quiz('e', 'Which constraint do map keys need?', ['any', 'comparable', 'cmp.Ordered', 'error'], 1, '== must work.', 'Keys must be comparable.')
K.quiz('m', 'What does ~float64 allow?', ['Only float64', 'Any type whose underlying type is float64', 'Any float', 'Pointers to float64'], 1, 'Underlying type.', 'So type Celsius float64 fits.')
K.quiz('m', 'Does Max(true, false) compile with Max[T cmp.Ordered]?', ['Yes', 'No, bool is not ordered', 'Only in Go 1.27', 'It panics'], 1, 'Type set.', 'bool is not in cmp.Ordered.')
K.quiz('m', 'How do you return "nothing" of type T?', ['return nil', 'var zero T, return zero', 'return T()', 'return 0'], 1, 'Zero value.', 'nil is not valid for every T.')
K.quiz('m', 'What did Go 1.27 add to generics?', ['Generic interfaces', 'Methods with their own type parameters', 'Templates', 'Operator overloading'], 1, 'Generic methods.', 'func (l *List[T]) Map[U any](...).')
K.quiz('h', 'Can a generic method satisfy an interface method?', ['Yes', 'No, and interfaces cannot declare generic methods', 'Only with any', 'Only for pointers'], 1, 'Go 1.27 rule.', 'Generic methods do not implement interface methods.')
K.quiz('h', 'Should you replace io.Reader parameters with generics?', ['Yes always', 'No, behaviour that varies is a job for interfaces', 'Only for speed', 'Only for files'], 1, 'Interfaces for behaviour.', 'Generics fit when the data type varies.')
K.quiz('x', 'Interview: how does the Go compiler implement generics?', ['Full copy per type like C++', 'GC shape stenciling with dictionaries', 'Boxing everything as any', 'At run time only'], 1, 'Shapes.', 'Types with the same shape share code, a dictionary gives the details.')

K.calc('e', 'Max(3, 7)?', '7', 'The bigger.', ['3 &gt; 7 is false.', 'Return b.', eq('7')], check=7)
K.calc('e', 'Sum([]float64{0.5, 0.25})?', '0.75', 'Add.', ['0.5 + 0.25.', 'Both float64.', eq('0.75')], check=0.75)
K.calc('m', 'Average of Celsius 30, 32, 31, 35?', '32', 'Sum and divide.', ['30 + 32 + 31 + 35 = 128.', '128 / 4.', eq('32')], check=32)
K.calc('m', 'Stack: push 1, 2, 3, pop, push 4, pop. What was the last pop?', '4', 'Last in, first out.', ['After pushes: 1 2 3.', 'pop gives 3, then push 4: 1 2 4.', eq('pop gives 4')], check=4)
K.calc('h', 'How many concrete types does ~int | ~int64 | ~float64 allow if your package defines 2 types based on int?', '5', 'Count the named ones too.', ['int, int64, float64: 3.', 'Your 2 types based on int.', eq('3 + 2 = 5 (in this program)')], check=5)
K.calc('h', 'names.Map(len) on ["asha", "ravi", "go"]. Sum of the results?', '10', 'Lengths.', ['4 + 4.', '+ 2.', eq('10')], check=10)

K.must('Syntax', 'func F[T C](x T) T and type S[T any] struct. Methods use S[T].')
K.must('Constraints', 'any, comparable, cmp.Ordered, unions with |, ~T for underlying types.')
K.must('Inference', 'Type arguments are usually inferred. var zero T gives a zero value.')
K.must('Go 1.27', 'Methods may have their own type parameters. Interfaces may not, and generic methods never implement interface methods.')
K.must('Choosing', 'Generics for containers and helpers. Interfaces for behaviour. Write concrete code first.')

T = K.topic(
    slug='go-generics', topic='go-generics', step=(3, 'Generic code and iteration', 'go-d3', 'Generics, generic methods and iterators.', 'Advanced'),
    title='Generics', short='Generics', badge='3.1', minutes=50,
    lead='Write code once for many types: type parameters, constraints and type sets, generic types like Stack[T], and the new generic methods of Go 1.27.',
    desc='Go generics, type parameters, constraints, type sets, tilde underlying types, any, comparable, cmp.Ordered, type inference, generic types, generic methods Go 1.27, generics versus interfaces, GC shape stenciling',
    summary='Type parameters, constraints, generic types and Go 1.27 generic methods.',
    keywords=['generics', 'type parameter', 'constraint', 'comparable', 'generic methods'],
    recap='<p>Generics let one piece of code serve many types with full compile time checks. Go 1.27 extends them to methods.</p>',
    added='2026-12-03')
