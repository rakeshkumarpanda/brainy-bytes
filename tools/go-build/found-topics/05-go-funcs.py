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
<h3>The recipe card</h3>
<p>On a recipe card it says at the top, &ldquo;Pancakes&rdquo;. Below it, what you need: flour, milk, eggs. Then what to do. And at the end there are pancakes. If somebody writes in another recipe &ldquo;serve with pancakes&rdquo;, then they do not copy out the whole thing. They write the name, and everybody knows where to look.</p>
<p>A function is a recipe card. A name, what goes in, what is done, what comes out. You write it once and use it as often as you like. And if you find out that a pinch of salt is missing, then you change it in one place.</p>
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
<h3>Reading a function aloud</h3>
<p><code>func add(a, b int) int</code>. Read it from left to right: &ldquo;function add takes a and b, both int, and gives an int.&rdquo; In Go the type stands behind the name, the other way round compared with C or Java. After a day it no longer bothers you, and with complicated things it is easier to read, since one reads from left to right and not from the inside to the outside.</p>
<p>If two parameters next to each other have the same type, one writes it once. <code>greet</code> has nothing behind the bracket, so it gives nothing back. It only does something. <code>area(4, 3.5)</code> makes 14.</p>
<h3>What happens when calling</h3>
<p>You are in the middle of cooking and have to look at the card with the pancakes. You put a finger on the place where you were, go to the other card, do what it says, and come back to your finger.</p>
<p>The computer has a pile of notes for this, the call stack. With each call one goes on top, with the place to which it has to go back and the variables of this function. With <code>return</code> the top one is taken away. Press &ldquo;Step line by line&rdquo; in the program and watch how the pile grows and gets smaller again.</p>
<p>From this follows something important. What you give to a function is copied onto its note. If <code>add</code> changes its <code>a</code>, then nothing changes for you. In the section on pointers you will learn how to do it differently if you want to.</p>
{table(['Part', 'Example', 'Meaning'], [
    ['Keyword', 'func', 'Starts every function'],
    ['Name', 'add', 'Capital first letter means other packages can use it'],
    ['Parameters', '(a, b int)', 'Inputs, each with a type after the name'],
    ['Result types', 'int or (int, error)', 'What comes back'],
    ['Body', '{ return a + b }', 'The work']])}
<h3>How large should a card be</h3>
<p>A good function does one thing, and you can say it in one sentence without the word &ldquo;and&rdquo;. &ldquo;Reads the order, checks the address and sends the e-mail&rdquo; are three. If you have to scroll in order to see the end of it, it is probably too long. And if you look for a name and only find <code>doStuff</code>, then the function does not yet know what it wants to be.</p>
{note('Go passes arguments by value. The function gets a copy of each argument. To let a function change your variable, pass a pointer (Data section).', 'tip')}
''', kw=['function', 'func', 'parameters', 'return', 'pass by value', 'exported names'])

K.lesson('multi', 'Many results and errors', f'''
<h3>The cash machine and the slip</h3>
<p>You put your card into a cash machine and ask for 50. Two things can happen. There is money. Or a slip comes out on which it says why there is none. What it never does: it does not simply give you 0 and leave you to guess. And it does not explode either.</p>
<p>Many languages explode. They throw an exception, and somebody somewhere further up has to catch it, if they thought of it. Go took the slip. A function that can go wrong gives you two things back, the result and an error.</p>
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
<h3>Dividing with a slip</h3>
<p><code>divide(10, 2)</code> gives 5 and nil. nil means that there is no slip. <code>divide(1, 0)</code> gives 0 and an error with the text &ldquo;cannot divide by zero&rdquo;.</p>
<p>First look at the slip, then at the money. If there is an error, then the other value says nothing. The 0 is not a result there. It only stands there because something had to stand there.</p>
<p>In a Go program you will see <code>if err != nil</code> again and again. Newcomers complain about this, and they are right, it is a lot of typing. But try to look at it differently. In each such line somebody has thought for a moment about what happens if it goes wrong here. In other languages these places exist as well. One just does not see them.</p>
<h3>Results with names</h3>
<p><code>split(1999)</code> makes rupees and paise. Here the results have names already in the head. They behave like variables that start at 0, and a <code>return</code> with nothing behind it gives back what they have in them at the moment. 1999 / 100 is 19, the remainder is 99.</p>
<p>This is practical with short functions and when two numbers would otherwise be confused. With long functions rather write out what comes back. Otherwise the reader has to scroll up in order to find out what the bare <code>return</code> actually returns.</p>
<h3>The bin with the name underscore</h3>
<p>If you do not need one of the two values, you put it into <code>_</code>. With this you say to the reader, &ldquo;I know that something comes here, and I do not want it.&rdquo; With an error think twice. <code>result, _ := divide(a, b)</code> means, &ldquo;I do not care whether it went wrong.&rdquo; There are very few cases in which this is true.</p>
{note('Use bare returns only in short functions. In long ones they make it hard to see what is returned.', 'tip')}
''', kw=['multiple return values', 'error', 'nil', 'named results', 'bare return', 'blank identifier'])

K.lesson('variadic', 'Variadic functions and function values', f'''
<h3>&ldquo;How many are you?&rdquo;</h3>
<p>A waiter comes to a table. He does not have one form for two people, one for three and one for four. He asks how many there are and writes as many lines as are needed.</p>
<p><code>Println</code> is such a waiter. You can give it one thing or eight. Functions of this kind are called variadic, and you can write them yourself. Three dots in front of the last type, <code>nums ...int</code>, and then as many as you like can come. Inside it is simply a list.</p>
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
<h3>None is also a number</h3>
<p><code>sum()</code> with nothing gives 0. The list is empty, the loop runs zero times, the total stays at its starting value. Good programs do the right thing with nothing at all without anybody having thought about it specially. If you write something of your own, then always try out the empty case.</p>
<p><code>sum(bills...)</code> with the dots behind it is the opposite direction. You already have a list and pour it into the function. 120 plus 80 plus 300 is 500. Without the dots Go says that it wanted individual numbers and got a list. So dots in front collect, dots behind pour out.</p>
<h3>Handing over a function</h3>
<p>Now comes something that seems odd at first. In the last lines a function is put into a variable. <code>double := func(n int) int {{ return n * 2 }}</code>. It has no name of its own. It lies in the jar just as a number would.</p>
<p>And then it is handed to <code>apply</code>. This function says, &ldquo;Give me a list and tell me what I am to do with each one.&rdquo; It does not know what comes. Today it is doubling, tomorrow perhaps adding tax. 120, 80, 300 becomes 240, 160, 600.</p>
<p>It is like the difference between a washing machine that can only do one programme and one into which you put a card with the instructions. The machine takes care of the filling, turning and emptying, and what is special comes from outside. In the standard library you will meet this constantly. If you want to sort something, you give along a function that says which of two things comes first.</p>
''', kw=['variadic', '...', 'function values', 'higher order function', 'function literal', 'anonymous function'])

K.lesson('closures', 'Closures and recursion', f'''
<h3>The ticket roll at the cheese counter</h3>
<p>At the cheese counter there is a roll with numbers. You pull, 41. The next person, 42. The roll knows what comes next. Nobody has to tell it, and nobody can turn it back. At the fish counter hangs another one, and it has its own number.</p>
<p>A closure is a function with a memory. It carries around with it something from the place where it was made.</p>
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
<h3>Looking at the roll</h3>
<p><code>counter()</code> makes a variable <code>n</code> with 0 and gives back a function that increases this n by one. Normally n would be gone when counter is finished. But the function that has been returned still needs it. So Go keeps it.</p>
<p><code>next()</code> three times: 1, 2, 3. Then a second roll is made, <code>other</code>, and it begins at 1 again. Each has its own n. And nobody from outside can get at n. There is no <code>next.n</code>. This is a very small and very tight way of protecting something.</p>
<p>You will meet closures at every turn in Go, mostly without noticing. If you write a web server, you hand it functions that know the database, although nobody passes it to them each time.</p>
<h3>The function that calls itself</h3>
<p>You are standing in a queue and want to know which place you are in. You could lean out and count. Or you ask the person in front of you, &ldquo;Which place are you in?&rdquo; They do not know it either and ask the person in front of them. At some point the question reaches the first person. They say, &ldquo;One.&rdquo; The answer comes back, each adds one, and you know it.</p>
<p>This is called recursion. A function solves a problem by asking itself about a somewhat smaller one. <code>fact(4)</code> asks fact(3), this asks fact(2), this asks fact(1). fact(1) knows the answer: 1. Then it goes back: 2 × 1 is 2, 3 × 2 is 6, 4 × 6 is 24.</p>
<p>The first person in the queue is the most important one. This is called the base case. If they were missing, the question would go on forwards for ever, the pile of notes would grow and grow, and the program would stop. With each recursion ask yourself two things. When does it stop? And does it really get smaller each time?</p>
{deep('how deep can recursion go', '<p>Each goroutine starts with a small stack (a few kilobytes) that the runtime grows when needed, up to a limit of 1 GB on 64 bit systems by default. Very deep recursion ends in a fatal stack overflow error. For huge inputs, a loop is safer.</p>')}
<h3>Loop or recursion</h3>
<p>For the factorial a loop would have been just as good. Recursion is at its best where the thing itself has things of the same kind inside it. A folder with folders in it. A comment with answers that have answers. A family tree. If the thing is a simple row, then take a loop.</p>
''', kw=['closure', 'captured variable', 'recursion', 'base case', 'call stack', 'factorial'])

K.lesson('defer', 'defer, panic and recover', f'''
<h3>Switching the light off on the way out</h3>
<p>You go into the cellar and switch on the light. While you are looking for the preserving jars, the telephone rings, you run upstairs, and the light stays on until Sunday. If, when switching it on, you could say, &ldquo;And when I leave here, however that happens, it goes off&rdquo;, then this would not happen.</p>
<p>This is <code>defer</code>. You say it at the moment at which you begin something, and it happens when you leave the function. By the normal way, by an early return, or because something has crashed.</p>
{viz('godefer')}
<h3>Why the last one goes first</h3>
<p>In the animation three things are put aside: close the file, unlock, write into the log. They are carried out in the reverse order. First the log, then unlock, then close the file.</p>
<p>This has a reason. Think of getting dressed. First socks, then shoes. When undressing it has to be the other way round. If you opened a file first and then took something out of it, then you have to put this something back before you close the file. The last thing in is the first thing out. If somebody asks you in an interview, then the word for it is LIFO.</p>
<p>Tick the box for panic, and you see that the three still run. This is the whole point of it. If something breaks, then the light is still switched off.</p>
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
<h3>The line that everybody gets wrong</h3>
<p>Look for the output &ldquo;1: x was 1&rdquo;. When this line was put aside, x was 1. After that x was set to 99. At the end it nevertheless prints 1.</p>
<p>What is handed over is fixed at the moment of the defer. Only the call itself is put off. It is as if you wrote a slip, &ldquo;Buy bread, 2 of them&rdquo;, and changed your mind later. On the slip it still says 2. If you want the later value, then you put a small function around it that only looks when it runs.</p>
<p>And then read the order at the bottom. &ldquo;main body ends, x is 99&rdquo; comes first, then 1, then 2, then 3. The names in the program say it: what was put aside first runs last.</p>
<h3>Panic and recover</h3>
<p><code>safeDivide(1, 0)</code> really does divide by zero. The program would stop with a panic. This is the emergency brake of Go. It is pulled when something happens that must never happen: reading behind the end of a list, dividing by zero.</p>
<p>But in the function a small one has been put aside that calls <code>recover</code>. While everything is collapsing it is still run, catches the panic, and turns it into an ordinary error. &ldquo;recovered: runtime error: integer divide by zero&rdquo;. The program lives on.</p>
<p>This is powerful, and for this reason one should hardly use it. A web server does it at the outermost edge, so that one broken request does not tear down all the others. In the middle of your code, on the other hand, a normal error is right. Nobody pulls the emergency brake because they want to get off at the next station.</p>
{table(['Rule', 'What it means'], [
    ['Last in, first out', 'The newest defer runs first'],
    ['Arguments now, call later', 'defer f(x) copies x at the defer line'],
    ['Runs on panic too', 'Clean up still happens'],
    ['recover only in a deferred call', 'Anywhere else it returns nil']])}
{note('Use errors for things that can go wrong normally, like a missing file. Keep panic for real bugs or impossible states.', 'warn')}
''', kw=['defer', 'panic', 'recover', 'LIFO', 'cleanup', 'runtime error'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Write functions with parameters and results, and call them.</p>',
        '<p>Return (value, error), use variadic parameters, pass functions as values, write closures.</p>',
        '<p>defer for clean up, recover at boundaries such as an HTTP handler, know that arguments of defer are evaluated early.</p>',
        '<p>Escape analysis decides if a captured variable lives on the heap, inlining of small functions, and the cost of defer (almost free since Go 1.14 open coded defers).</p>')}
{grow('Write and call functions.', 'Handle errors and closures.', 'Reason about stacks, defer and panics.')}
<h3>A second example: the props of the Teatro Colibrí</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the small Teatro Colibrí in Oaxaca Rosa is responsible for everything behind the stage. She has a box with index cards. On each card there is one thing that has to be done, &ldquo;Set up the table&rdquo;, &ldquo;Fog&rdquo;, &ldquo;Thunder&rdquo;. On the sheet for the evening there are only the names. &ldquo;Scene 3: fog, thunder.&rdquo; In the past everything was written out in full on the sheet, eleven pages, and when the table got a fourth leg, she had to change it in five places.</p>
<p>On some cards something comes back. If somebody calls &ldquo;Fog&rdquo;, they get either fog or a slip from the technician: &ldquo;No more fluid.&rdquo; Rosa has got everybody used to looking at the slip before the curtain goes up. A young actor once did not look. He stood there and said, &ldquo;I cannot see my own hand in this fog&rdquo;, and everybody could see his hand very clearly.</p>
<p>The card &ldquo;Lights&rdquo; does not have a fixed number of lamps on it. &ldquo;As many as you tell me,&rdquo; it says. On one evening it is two, on another nine. On Tuesday, at a reading, it was none at all, and nobody had to change anything.</p>
<p>For the scene changes she has a card that is a bit special. &ldquo;Go through all the chairs and do with each of them what is on the second card.&rdquo; The second card is given along each time. Once it says &ldquo;turn round&rdquo;, another time &ldquo;cover with a cloth&rdquo;.</p>
<p>At the entrance stands a roll with numbers for the coats. In summer she put a second one there, for umbrellas. A new helper believed that they went on together and handed out 58 after 57 from the other roll. There were two people with a 58 on one evening, a coat and an umbrella. It ended in friendship.</p>
<p>The most important rule is written in red over the stage door. &ldquo;Whoever switches something on says straight away who switches it off.&rdquo; If the curtain opens, then on the same slip it says that it will be closed. If the fire door is unlocked, then it says that it will be locked again. After the performance the slips are worked through from the top to the bottom, and the newest lies on top. First the candles that were lit last. Right at the end the main switch.</p>
<p>One evening in the second act the electricity fails. The audience goes home, everybody runs about. Rosa takes the pile and works through it slip by slip, in the dark with a torch, just as after any other evening. Candles, trapdoor, gas, fire door. &ldquo;But we are not finished!&rdquo; says the director. &ldquo;We are leaving,&rdquo; says Rosa. &ldquo;So it is the same.&rdquo;</p>
<p>Only once did she pull the red handle beside the stage that stops everything. A lamp was burning. Since then somebody has asked her why she did not pull it when an actor forgot his lines. She thought it was a joke.</p>
<h3>A wrong belief</h3>
<p>&ldquo;defer is slow, one should do it by hand.&rdquo; This was true once. Since Go 1.14 it costs nearly nothing in most cases, about as much as an ordinary call. But the hand forgets. Somebody adds an early return in the middle a year later, and the file stays open. It does not show straight away. It shows after three weeks, when the server says that there are too many open files. Write the closing in the line directly below the opening. Then one sees at a glance that it is there.</p>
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
<p>Take something that you do every evening, cooking for instance, and look for what you begin and end. Cooker on, cooker off. Fridge open, fridge closed. In which order do you end things? Is it the reverse?</p>
<p>Then say without running it what this prints: three times <code>defer fmt.Print(i)</code> in a loop with i from 0 to 2. It is 210. The value of i was fixed each time when the slip was written, and the newest slip lies on top.</p>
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
