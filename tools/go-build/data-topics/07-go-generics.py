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
<h3>One cutter for every dough</h3>
<p>Somebody bakes stars. For the short pastry they have a star cutter. For the gingerbread they buy a second one, also a star, precisely the same size. For the marzipan a third. In the drawer there are now three identical cutters with three labels, &ldquo;Star, short pastry&rdquo;, &ldquo;Star, gingerbread&rdquo;, &ldquo;Star, marzipan&rdquo;. When one point bends, it has to be bent back on all three.</p>
<p>This sounds stupid. But before 2022 it was everyday life in Go. If you wanted the larger of two numbers, you wrote <code>MaxInt</code>, <code>MaxFloat</code> and <code>MaxString</code>, three functions with the same content, only with a different type at the top.</p>
<p>With generics you have one cutter. Which dough goes under it is said when you use it.</p>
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
<h3>Reading the square brackets</h3>
<p><code>func Max[T cmp.Ordered](a, b T) T</code>. T is a placeholder. It stands for a type that is not yet known. Behind it there is what must be true of it: it must be possible to put it in an order, so to ask with <code>&gt;</code> which one is larger.</p>
<p>Then a and b are of the kind T, and so is the result. This is a promise. Whoever puts in two texts gets a text. Whoever wants to mix a number and a text gets a refusal.</p>
<p>In the output there is 7, 2.5 and kiwi. Three calls, three types, one function. You did not have to say which type it is. Go looks at 3 and 7 and knows: int. &ldquo;kiwi&rdquo; is larger than &ldquo;apple&rdquo; because it comes later in the alphabet.</p>
<p><code>Sum</code> lists directly what is allowed, <code>int | float64</code>. And look at <code>var total T</code>. For int it is 0, for float64 it is 0.0. The zero value again. Without it one would not even know with what to begin adding.</p>
<p><code>Max[float64](3, 4.5)</code> says the type explicitly. This is necessary if Go cannot work it out or if you want it to be different.</p>
<h3>Why not simply any</h3>
<p>One could have written <code>any</code> for everything, &ldquo;everything fits&rdquo;. But two things of which one knows nothing cannot be compared. One would have to unpack them first. And if somebody hands in a number and a text, one only notices it when it is running, perhaps with a customer. With T the compiler notices it, with you, at your desk.</p>
<h3>What it looks like in the call</h3>
<p>You normally do not see that a function is generic. You write <code>Max(3, 7)</code>, as if it had only been built for whole numbers. All the effort lies with the one who wrote it. The one who uses it has nothing to do with the square brackets.</p>
<p>A small stumbling block. <code>Max(3, 4.5)</code> works, as Go turns the 3 into a 3.0 because both are written directly. But if you have two variables, one an int and the other a float64, then it is refused. T can only be one thing. Then you have to convert one of them, <code>Max(float64(a), b)</code>. This is the same rule that you know from the chapter on basics. Go never converts secretly.</p>
<p>By the way, for <code>max</code> and <code>min</code> you do not even need your own function. Since Go 1.21 both are built in. The program shows it because it is the shortest example with which one can understand all of it.</p>
''', kw=['generics', 'type parameter', 'Go 1.18', 'cmp.Ordered', 'type inference', 'type argument'])

K.lesson('constraints', 'Constraints and type sets', f'''
<h3>The height bar at the merry-go-round</h3>
<p>At the fairground there is a bar in front of the big wheel: &ldquo;From 1.20 metres.&rdquo; Nobody asks your name or where you come from. One condition is checked, and whoever meets it may go in. At the children&rsquo;s merry-go-round there is a different bar. At the shooting range one has to be 18.</p>
<p>The part behind T is such a bar. It says what a type has to be able to do so that it may go in.</p>
{viz('gogen')}
<h3>Who gets in</h3>
<p>In the animation somebody calls <code>Max</code> with different types. Two whole numbers: the underlying type is int, int is in the set, it is allowed, 7 comes out.</p>
<p>Take <code>Celsius</code>. This is a type of its own that somebody has built on a float64. On the bar it says <code>~float64</code>, with a small wavy line. This means: float64 and everything built on it. So it may go in. Without the wavy line it would be refused, although there is nothing but a number inside.</p>
<p>Take bool. Is true larger than false? Go says that this is not a sensible question. Refused. And two slices? One cannot ask which is larger either. Refused, and you learn it before the program has even started.</p>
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
<h3>An average that stays a temperature</h3>
<p><code>Average</code> accepts everything that is a Number, and that is a bar of your own with three types. Four days with 30, 32, 31 and 35 degrees. Together 128, divided by 4 is 32. The output says 32.</p>
<p>What one does not see in the output: this 32 is a Celsius and not a naked number. If you now wanted to add it to a Fahrenheit, Go would stop you. In 1999 a space probe was lost at Mars because one team calculated in pounds and the other in newtons. It cost about 125 million dollars. Types that say what they mean are not pedantry.</p>
<p><code>count</code> is of the kind T too. Otherwise one would be dividing a Celsius by a whole number, and this is not allowed.</p>
<p><code>IndexOf</code> only wants to know whether two things are equal. For this <code>comparable</code> is enough. &ldquo;c&rdquo; is in place 2.</p>
{table(['Constraint', 'Allows', 'From'], [
    ['<code>any</code>', 'every type', 'built in'],
    ['<code>comparable</code>', 'types that work with == and !=', 'built in'],
    ['<code>cmp.Ordered</code>', 'integers, floats and strings (with ~)', 'cmp package (Go 1.21)'],
    ['<code>~int | ~float64</code>', 'those underlying types', 'your own interface'],
    ['<code>interface{{ String() string }}</code>', 'types with that method', 'your own interface']])}
<h3>Demand as little as possible</h3>
<p>A bar that is higher than necessary keeps people out without a reason. If you only need <code>==</code>, do not demand Ordered. If you need nothing at all, because you are only passing things on, then take <code>any</code>. The question is always: what do I really do with T in this function?</p>
<h3>Building a bar of your own</h3>
<p>Say that you want to add up amounts of money, and in your program money is <code>type Cents int64</code>. You want a function <code>Total</code> that works for Cents and for normal int64. The bar is called <code>~int64</code>. If you forget the wavy line, then Cents stays outside, and the message reads: &ldquo;Cents does not satisfy int64 (possibly missing ~ for int64)&rdquo;. Go has already guessed what you have forgotten.</p>
<p>A bar can also demand a method. If you write the types in one line of the interface and <code>Name() string</code> in the next, it means: something built on a whole number or a text that also has a name. You will hardly ever need this. But in the standard library you will meet such bars, and now you can read them.</p>
<p>Such a set of types may only be used as a bar, by the way. You cannot create a variable of the type <code>Number</code>. It is not a thing. It is a condition.</p>
''', kw=['constraint', 'type set', '~', 'underlying type', 'comparable', 'any', 'union'])

K.lesson('types', 'Generic types', f'''
<h3>Stacking crates</h3>
<p>There are crates that can be stacked. The way they are stacked is always the same: one on top, and one can only get at the top one. Whether there are apples or bottles in them does not matter. But an apple crate stays an apple crate. Nobody wants to reach into it in the dark and hold a bottle in their hand.</p>
<p><code>Stack[T any]</code> is a pile for anything. As soon as you write <code>Stack[string]</code>, it is a pile for texts, and only for texts.</p>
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
<h3>Two plates</h3>
<p>plate 1 goes on it, plate 2 goes on it. <code>Pop</code> takes the top one, so plate 2, and one is left. The output says <code>plate 2 1</code>.</p>
<p>And if the pile is empty? Then there is nothing to give back. But the function has promised a T. What does one take if one does not know what T is? <code>var zero T</code>, the zero value of whatever it is. And next to it a <code>false</code>, so that everybody knows that this was not a real plate. The pattern with the second value that you know from the map.</p>
<p><code>Pair[K, V]</code> has two placeholders, one for the key and one for the value. In the program it is a text and a number, age and 9.</p>
<h3>What there already is</h3>
<p>You do not have to build much yourself. The packages <code>slices</code> and <code>maps</code> consist of generic functions. <code>sync.OnceValue</code> calculates something precisely once, no matter of what type. Look there before you write a cutter yourself. For a pile, by the way, a plain slice is mostly enough, as you saw in the table of the chapter on slices.</p>
<h3>A set that everybody can read</h3>
<p>In the chapter on maps a set was made from <code>map[string]struct{{}}</code>. It works, but anyone who sees <code>seen["red"] = struct{{}}{{}}</code> for the first time will frown. With a type of your own one can hide this.</p>
<p><code>type Set[T comparable] map[T]struct{{}}</code>, and three small methods with it, Add, Has and Len. From then on it says <code>colours.Add("red")</code> and <code>colours.Has("blue")</code>. The placeholder has to be comparable, since it is going to be a key in a map. You know why this is so: a tag must be something of which one can say clearly whether two are equal.</p>
<p>Twelve lines, written once, tested once, used for texts, for numbers and for points on a game board. This is about the size at which a generic type is a pleasure. If yours has 200 lines and four placeholders, then sleep on it.</p>
''', kw=['generic type', 'generic struct', 'Stack', 'Pair', 'zero value of T'])

K.lesson('methods127', 'Generic methods (Go 1.27)', f'''
<h3>The machine that turns fruit into something else</h3>
<p>A press in the village takes apples. In front apples go in, at the back juice comes out. In another year somebody wants to make vinegar out of it, or jelly. The input stays the same, the output is different each time.</p>
<p>Until the summer of 2026 a method in Go could not do this. A list of T could have methods, but in them only T was allowed to occur. A <code>Map</code> that turns a list of texts into a list of numbers needs a second placeholder, and this was forbidden with methods. One had to write a loose function. Since Go 1.27 it is allowed.</p>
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
<h3>From names to lengths</h3>
<p>In the list there are &ldquo;asha&rdquo; and &ldquo;ravi&rdquo;. <code>names.Map(...)</code> with a function that returns the length gives <code>[4 4]</code>. The list consisted of texts, the new one consists of numbers. With <code>strings.ToUpper</code> it is texts again, <code>[ASHA RAVI]</code>. U is recognised by Go from the function that you hand over.</p>
<p>One can now read such chains from left to right. Take the names, turn them into this, keep only those. Before that one had to read from the inside out, as with brackets in maths.</p>
{note('Your go.mod needs go 1.27 or newer to use generic methods.', 'tip')}
<h3>The one limit</h3>
<p>An interface may not demand such a method. &ldquo;Must be able to turn itself into anything&rdquo; cannot be put on a notice, since the compiler would not know how many versions it should prepare. So such a method is a convenience for people and never a reason for something to fit an interface.</p>
<h3>Reading it out loud</h3>
<p><code>func (l *List[T]) Map[U any](f func(T) U) *List[U]</code>. From left to right: this is a method of a list of T. It is called Map. It brings along a placeholder of its own, U, which can be anything. It takes a function that turns a T into a U. And it gives back a list of U.</p>
<p>If you put in a function that counts the letters, then T is a text and U is a number, and the line reads: from a list of texts and a rule from text to number, a list of numbers is made. Say it to yourself with real types whenever such a line confuses you. With T = apple and U = juice it is only a sentence about a press.</p>
''', kw=['generic methods', 'Go 1.27', 'method type parameters', 'Map method'])

K.lesson('when', 'When to use generics', f'''
<h3>Two different questions</h3>
<p>Somebody has a parcel service. &ldquo;We carry everything, no matter what is in it.&rdquo; This is one kind of generality. The way of working is always the same, the content varies.</p>
<p>Next door there is a theatre agency. &ldquo;We need somebody who performs.&rdquo; The singer sings, the magician does magic. The request is always the same, but what happens is different for each one.</p>
<p>The parcel service is generics. The theatre agency is an interface.</p>
{versus('Generics against interfaces', ['Question', 'Generics', 'Interfaces'], [
    ['What varies', 'The type of the data', 'The behaviour (methods)'],
    ['Checked', 'At compile time per call', 'At compile time, dispatched at run time'],
    ['Good for', 'Containers, slice and map helpers, Max, Map, Filter', 'Plugins, io.Reader, http.Handler, mocks'],
    ['Cost', 'Code may be specialised per type shape', 'A small indirect call']], 'Use generics for the same algorithm on many types. Use interfaces for many behaviours behind one method set.')}
<h3>A test that nearly always works</h3>
<p>Ask: does the function do precisely the same thing for each type? Finding the largest, turning round, storing on a pile, counting. Then a placeholder. Or does each type do something of its own, calculate its own area, save itself in its own way? Then an interface.</p>
<p>And the most frequent answer is: neither. If you have only one type, write the function for this one type. The people who make Go advise: first write it normally. If you write the same thing a second time for another type, then consider it. Not before. Code with four placeholders in the brackets is read by nobody with joy.</p>
{deep('how Go compiles generics', '<p>Go uses a mix called GC shape stenciling with dictionaries. Types with the same memory shape, for example all pointer types, share one compiled copy, and a hidden dictionary passes the type details. This keeps binaries small, at a small speed cost compared with fully specialised code.</p>')}
<h3>Three small cases</h3>
<p>A function is to turn round the order in a slice. For numbers, texts, orders. The same thing happens each time, no matter what is in it. Placeholder.</p>
<p>A function is to print an invoice as a PDF, as a web page or as plain text. With each of the three something completely different happens. Interface with a method <code>Render</code>.</p>
<p>A function is to calculate the postage for a parcel. There is one kind of parcel. Neither. Write <code>func Postage(p Parcel) Cents</code> and go and have lunch.</p>
<p>If you catch yourself writing a type switch on T inside a generic function, &ldquo;if T is an int, then do this, otherwise that&rdquo;, then this is a clear sign. You wanted an interface.</p>
''', kw=['when to use generics', 'generics versus interfaces', 'GC shape stenciling', 'dictionaries'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Call generic functions such as slices.Max and Max[T].</p>',
        '<p>Write functions and types with type parameters and constraints like any, comparable and cmp.Ordered.</p>',
        '<p>Type sets with ~, constraint interfaces, inference rules, generic methods in Go 1.27.</p>',
        '<p>Performance of shape stenciling, avoiding over abstraction, and designing generic library APIs that stay readable.</p>')}
{grow('Use generic helpers.', 'Write generic code.', 'Know when not to.')}
<h3>A second example: the label printer of the Kowalczyk brewery</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the Kowalczyk brewery in Wrocław there is a machine for labels. It was built for beer. Bottle in, label on, bottle out. When the family begins to make lemonade, old Mr Kowalczyk has a second machine built. It is the same, only on the side it says &ldquo;Lemonade&rdquo;. For the apple juice there comes a third.</p>
<p>In the hall it gets cramped. Then a part breaks in all three, one after the other, since they are all the same. The mechanic, Jagoda, repairs the first on Monday, the second on Tuesday, and forgets the third. On Friday there are 800 bottles of apple juice with crooked labels.</p>
<p>&ldquo;Why do you have three?&rdquo; she asks. &ldquo;Because one is beer and one is lemonade,&rdquo; says Mr Kowalczyk. &ldquo;Does the machine know that?&rdquo; He has never thought about it. She paints over the writing on the side. &ldquo;Bottle goes in here.&rdquo;</p>
<p>On the first day somebody puts in a jar of gherkins. It falls over. Jagoda makes a stencil out of metal in front of the entrance. Whatever fits through it may go in. What is in it does not matter. The stencil is a little wider than a beer bottle, so that the new slim bottles that are made from the same mould fit through as well. The jar does not fit. It is turned away before it is on the belt, and not only when it is lying there in pieces.</p>
<p>The daughter wants more. &ldquo;It should also be able to fill, and weigh, and pack.&rdquo; Jagoda draws it. The drawing has eleven stencils. &ldquo;Who is to operate this?&rdquo; she asks. The drawing is hanging in the toilet today.</p>
<p>At the end of the belt there are two people who pack. The crates are stacked, always in the same way. A crate with beer is a crate with beer. In the beginning they had only written &ldquo;crate&rdquo; on it. In a restaurant 20 bottles of lemonade were opened at a beer tasting, and it became a very quiet evening.</p>
<p>And then there is the tasting room, in which each kind is served in its own way. The dark beer is poured slowly, the wheat beer with a swirl, the lemonade with ice. &ldquo;Could we not have one machine for that too?&rdquo; asks Mr Kowalczyk, who has got a taste for it. &ldquo;No,&rdquo; says Jagoda. &ldquo;There each one does something different. You need people who know how theirs works. You only tell them, &rsquo;Pour, please.&rsquo;&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Generics make my program faster.&rdquo; Sometimes a bit, compared with any, since nothing has to be packed and unpacked. But it was not built for this. It was built so that you do not write the same thing three times and so that the compiler can go on helping you. If you use it for the speed, then measure it. In one of two cases you will be disappointed.</p>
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
<p>Look in your kitchen for a cutter and for a theatre agency. The cutter: something that does the same with everything, a sieve for instance. The agency: something that everybody is asked to do and does in their own way, &ldquo;Lay the table, please&rdquo; with three different family members.</p>
<p>Then say for each whether the bar is <code>any</code>, <code>comparable</code> or <code>cmp.Ordered</code>: turning a list round. Finding duplicates. Finding the smallest. The answers are any, comparable and Ordered.</p>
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
