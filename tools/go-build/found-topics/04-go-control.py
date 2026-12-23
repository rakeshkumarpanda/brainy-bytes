# Foundations 2.2: operators, if, for, switch, break, continue, labels. Checked against the Go specification (operators
# and precedence, if with a simple statement, for clauses, range, switch with no automatic fall through, fallthrough,
# labeled break and continue) and the Go 1.22 release notes (each loop iteration gets a new variable, range over int).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-control')
K = Kit()

K.lesson('ops', 'Operators', f'''
{talk('Operators are the small symbols that do maths and comparisons. Go has the usual ones: plus, minus, times, divide and remainder. Dividing two ints throws away the decimal part, so 7 divided by 2 is 3. The remainder operator, the percent sign, gives what is left over, so 7 percent 2 is 1. Comparisons give a bool. And the logical operators and, or, and not join conditions. Go checks and and or from left to right and stops early when the answer is already known.')}
{table(['Operator', 'Meaning', 'Example', 'Result'], [
    ['+ - * /', 'Add, subtract, multiply, divide', '7 / 2', '3 (ints cut the decimals)'],
    ['%', 'Remainder', '7 % 2', '1'],
    ['== != < <= > >=', 'Compare', '3 <= 4', 'true'],
    ['&& || !', 'And, or, not', 'age >= 18 && hasID', 'true only if both are true'],
    ['& | ^ &^ << >>', 'Bit operators', '1 << 3', '8'],
    ['+= -= *= /= ++ --', 'Update in place', 'n++', 'a statement, not a value']])}
{fx('Integer division and remainder', 'a = (a / b) * b + a % b', 'For 7 and 2: 7 = 3 * 2 + 1. The remainder takes the sign of a, so -7 % 2 is -1.', key=True)}
{note('In Go, n++ is a statement. You cannot write x := n++ or use it inside another expression, and there is no ++n.', 'warn')}
''', kw=['operators', 'integer division', 'remainder', 'modulo', 'logical operators', 'short circuit', 'increment'])

K.lesson('if', 'if and else', f'''
{talk('An if statement runs code only when a condition is true. Go needs no brackets around the condition, but it always needs the curly braces, even for one line. A special Go habit is the if with a short statement before the condition, separated by a semicolon. It is used all the time for errors: you call a function, keep its error in a variable that only lives inside the if, and check it at once.')}
{gorun('ifs', """
package main

import (
	"fmt"
	"strconv"
)

func grade(marks int) string {
	if marks >= 90 {
		return "A"
	} else if marks >= 75 {
		return "B"
	} else if marks >= 50 {
		return "C"
	}
	return "Try again"
}

func main() {
	fmt.Println(grade(95), grade(80), grade(55), grade(20))
	if n, err := strconv.Atoi("123"); err == nil {
		fmt.Println("number plus one:", n+1)
	} else {
		fmt.Println("not a number")
	}
}
""", {9: 'No brackets around the condition, but braces are required.',
      11: 'else if must sit on the same line as the closing brace.',
      16: 'Go style returns early instead of a final else.',
      21: 'A short statement before the condition. n and err only exist inside this if and its else.'})}

<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>
<div class="viz" data-viz="pk" data-pk="cf-if" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-ifelse" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-elif" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-nested" data-lang="go"></div>
''', kw=['if', 'else', 'else if', 'if with short statement', 'early return'])

K.lesson('for', 'for: the only loop', f'''
{talk('Go has exactly one loop keyword, for, and it does the job of for, while and do-while from other languages. The classic form has three parts: a start, a condition checked before every pass, and a post statement run after every pass. Leave out the first and last parts and you have a while loop. Leave out everything and the loop runs forever until you break out. Since Go 1.22 you can also range over a number: for i := range 5 counts from 0 to 4.')}
{viz('goloop')}
{gorun('loops', """
package main

import "fmt"

func main() {
	sum := 0
	for i := 1; i <= 5; i++ {
		sum += i
	}
	fmt.Println("1+2+3+4+5 =", sum)

	n := 27
	steps := 0
	for n != 1 {
		if n%2 == 0 {
			n /= 2
		} else {
			n = 3*n + 1
		}
		steps++
	}
	fmt.Println("Collatz steps from 27:", steps)

	for i := range 3 {
		fmt.Print(i, " ")
	}
	fmt.Println()
}
""", {7: 'The three part loop: start, condition, post.',
      14: 'Only a condition: this is Go\'s while loop.',
      15: '% 2 == 0 means n is even.',
      24: 'Range over an int (Go 1.22 and newer): i takes 0, 1 and 2.'})}

<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>
<div class="viz" data-viz="pk" data-pk="cf-for" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-while" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-dowhile" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-infinite" data-lang="go"></div>
''', kw=['for loop', 'while loop', 'infinite loop', 'range over int', 'Collatz', 'Go 1.22'])

K.lesson('range', 'range, break, continue and labels', f'''
{talk('The range form walks over the items of a collection: the index and value of a slice, the key and value of a map, or the characters of a string. break leaves the loop at once and continue jumps to the next pass. When loops are inside loops, a label lets break or continue name which loop you mean. And since Go 1.22, each pass of a for loop gets a brand new loop variable, which fixed an old bug where closures and goroutines all saw the last value.')}
{gorun('ranges', """
package main

import "fmt"

func main() {
	fruits := []string{"apple", "banana", "cherry"}
	for i, f := range fruits {
		fmt.Println(i, f)
	}
	for _, n := range []int{4, 7, 10, 13} {
		if n%2 == 0 {
			continue
		}
		fmt.Println("first odd:", n)
		break
	}
outer:
	for r := 0; r < 3; r++ {
		for c := 0; c < 3; c++ {
			if r*c == 2 {
				fmt.Println("found at", r, c)
				break outer
			}
		}
	}
}
""", {7: 'range gives the index and a copy of each element.',
      10: 'The blank identifier _ throws away the index we do not need.',
      12: 'continue skips the rest of this pass.',
      15: 'break leaves the loop.',
      17: 'A label names the outer loop.',
      22: 'break outer leaves both loops at once.'})}
{deep('the Go 1.22 loop variable change', '<p>Before Go 1.22, a loop like <code>for i := 0; i &lt; 3; i++</code> had one variable i shared by every pass. Goroutines or closures created in the loop often all saw the final value. From Go 1.22, in modules whose go.mod says go 1.22 or newer, every pass gets its own copy, so each closure sees its own value.</p>')}

<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>
<div class="viz" data-viz="pk" data-pk="cf-foreach" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-nested-loops" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-break" data-lang="go"></div>
<div class="viz" data-viz="pk" data-pk="cf-continue" data-lang="go"></div>
''', kw=['range', 'break', 'continue', 'labels', 'nested loops', 'loop variable', 'Go 1.22'])

K.lesson('switch', 'switch', f'''
{talk('A switch picks one branch from many. Go switches are cleaner than in C or Java: each case stops on its own, so you do not write break, and a case can list several values. A switch with no value after the keyword works like a neat if else chain, where each case is a condition. If you really want to fall into the next case, you must say fallthrough, and that is rare.')}
{gorun('switches', """
package main

import "fmt"

func kind(day string) string {
	switch day {
	case "Sat", "Sun":
		return "weekend"
	case "Mon", "Tue", "Wed", "Thu", "Fri":
		return "weekday"
	default:
		return "not a day"
	}
}

func bmi(w, h float64) string {
	b := w / (h * h)
	switch {
	case b < 18.5:
		return "under"
	case b < 25:
		return "normal"
	default:
		return "over"
	}
}

func main() {
	fmt.Println(kind("Sun"), kind("Wed"), kind("Moon"))
	fmt.Println(bmi(60, 1.70), bmi(90, 1.70))
}
""", {6: 'switch on a value. Cases are checked from top to bottom.',
      7: 'One case can list several values.',
      11: 'default runs when no case matches.',
      18: 'A switch with no value: each case is a full condition, like an if else chain.'})}
{versus('switch in Go against C and Java', ['Feature', 'C and Java', 'Go'], [
    ['Stop after a case', 'Needs break', 'Automatic'],
    ['Fall into next case', 'Automatic (bug source)', 'Only with fallthrough'],
    ['Several values', 'Several case lines', 'case 1, 2, 3:'],
    ['Conditions as cases', 'No', 'switch with no value']], 'Go switches are safer and shorter.')}

<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>
<div class="viz" data-viz="pk" data-pk="cf-switch" data-lang="go"></div>
''', kw=['switch', 'case', 'default', 'fallthrough', 'tagless switch', 'BMI'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>if picks a path, for repeats, switch chooses one of many.</p>',
        '<p>if with a short statement, the four shapes of for, range, labels, switch with several values and no value.</p>',
        '<p>Short circuit evaluation, per iteration loop variables, type switches (later chapter), writing loops that always end.</p>',
        '<p>How the compiler turns switches into jump tables or binary search, and loop invariants for proving code correct.</p>')}
{grow('Write if and for.', 'Use range, labels and switch well.', 'Reason about loop correctness.')}
{task('fizz', 'e', 'FizzBuzz to 15', '<p>For numbers 1 to 15, print Fizz for multiples of 3, Buzz for multiples of 5, FizzBuzz for both, and the number otherwise, each on its own line.</p>', """
package main

import "fmt"

func main() {
	for i := 1; i <= 15; i++ {
		fmt.Println(i)
	}
}
""", """
package main

import "fmt"

func main() {
	for i := 1; i <= 15; i++ {
		switch {
		case i%15 == 0:
			fmt.Println("FizzBuzz")
		case i%3 == 0:
			fmt.Println("Fizz")
		case i%5 == 0:
			fmt.Println("Buzz")
		default:
			fmt.Println(i)
		}
	}
}
""", '1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz\n', 'Check 15 first, or both rules will never meet.')}
''', kw=['beginner', 'expert', 'FizzBuzz'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Operators</b>: int division cuts, % is the remainder, && and || stop early, ++ is a statement.',
    '<b>if</b> needs braces, no brackets, and can start with a short statement like <code>if err := f(); err != nil</code>.',
    '<b>for</b> is the only loop: three part, condition only (while), forever, range over slices, maps, strings and ints.',
    '<b>break, continue</b> and labels control loops. Since Go 1.22 every pass gets a new loop variable.',
    '<b>switch</b> stops after each case, allows several values per case and works with no value as an if chain.'],
    'Foundations 2.3: functions, multiple results, closures and defer.')}
''', kw=['summary'])

K.quiz('e', 'What is 7 / 2 when both are ints?', ['3.5', '3', '4', 'error'], 1, 'Ints cut.', 'Integer division drops the fraction.')
K.quiz('e', 'How many loop keywords does Go have?', ['3', '1', '2', '4'], 1, 'Only for.', 'for covers every kind of loop.')
K.quiz('e', 'What does continue do?', ['Ends the program', 'Skips to the next pass of the loop', 'Leaves the loop', 'Restarts the loop'], 1, 'Next pass.', 'break leaves, continue skips ahead.')
K.quiz('e', 'Does a Go switch case need break?', ['Yes always', 'No, each case stops on its own', 'Only the last', 'Only default'], 1, 'Unlike C.', 'Go adds the break for you.')
K.quiz('m', 'What is -7 % 2 in Go?', ['1', '-1', '3', '0'], 1, 'Sign of the left side.', 'The remainder has the sign of the dividend.')
K.quiz('m', 'What does for i := range 3 give i?', ['1, 2, 3', '0, 1, 2', '0 to 3', 'a compile error'], 1, 'Go 1.22 range over int.', 'It counts 0 up to n - 1.')
K.quiz('m', 'How do you leave two nested loops at once?', ['break twice in one line', 'A label on the outer loop and break label', 'return 2', 'goto end only'], 1, 'Name the loop.', 'break outer leaves the labelled loop.')
K.quiz('m', 'In <code>if n, err := f(); err == nil { }</code>, where does n exist?', ['Everywhere in the function', 'Only inside the if and its else blocks', 'Only after the if', 'Nowhere'], 1, 'Scoped to the statement.', 'Short statement variables live only in the if and else.')
K.quiz('h', 'Which is true about x := n++ in Go?', ['x gets n', 'x gets n+1', 'It does not compile, ++ is a statement', 'It panics'], 2, 'Not an expression.', 'Increment is a statement in Go.')
K.quiz('h', 'What changed for loop variables in Go 1.22?', ['They became constants', 'Each iteration gets a new variable', 'They became global', 'They must be typed'], 1, 'Closures in loops.', 'Fixes closures and goroutines seeing the last value.')
K.quiz('h', 'What does fallthrough do?', ['Skips all cases', 'Runs the next case body without checking its condition', 'Ends the switch', 'Loops the switch'], 1, 'Explicit fall.', 'It continues into the next case body unconditionally.')
K.quiz('x', 'Interview: in a && b, when is b not evaluated?', ['Never', 'When a is false', 'When a is true', 'Always evaluated'], 1, 'Short circuit.', 'false && anything is false, so Go skips b. This lets you write p != nil && p.ok safely.')

K.calc('e', 'What is 17 % 5?', '2', 'What is left.', ['5 goes into 17 three times.', '3 &times; 5 = 15.', eq('17 - 15 = 2')], check=2)
K.calc('e', '<code>for i := 0; i &lt; 10; i += 3</code> runs how many times?', '4', 'List the values.', ['i = 0, 3, 6, 9.', 'i = 12 fails the check.', eq('4 passes')], check=4)
K.calc('m', 'What is the sum 1 + 2 + ... + 100 that a for loop computes?', '5050', 'Gauss: n(n+1)/2.', ['n = 100.', '100 &times; 101 / 2.', eq('5050')], check=5050)
K.calc('m', 'A loop runs while n != 1 on n = 6 using Collatz rules. How many steps?', '8', '6, 3, 10, 5, 16, 8, 4, 2, 1.', ['6 to 3 to 10 to 5 to 16.', 'then 8, 4, 2, 1.', eq('8 steps')], check=8)
K.calc('h', 'Nested loops r from 0 to 2 and c from 0 to 2 stop with break outer when r*c == 2. How many (r, c) pairs are checked including the one that breaks?', '6', 'Walk row by row.', ['Row 0: 3 pairs, none hit.', 'Row 1: (1,0), (1,1), (1,2) hits at c = 2.', eq('3 + 3 = 6 pairs')], check=6)
K.calc('h', 'BMI for 60 kg and 1.70 m, to 1 decimal?', '20.8', 'w / h squared.', ['1.70 &times; 1.70 = 2.89.', '60 / 2.89 = 20.76.', eq('20.8')], check=20.8, tol=0.05)

K.must('Operators', 'int / int truncates, % takes the sign of the left side, && and || short circuit, ++ and -- are statements.')
K.must('if', 'Braces always, no brackets. <code>if v, err := f(); err != nil { }</code> scopes v and err to the if.')
K.must('for', 'One loop keyword: three part, while style, forever, range over slice, map, string, channel and int (Go 1.22).')
K.must('Loop control', 'break, continue and labels for nested loops. Go 1.22 gives every iteration its own variable.')
K.must('switch', 'No break needed, several values per case, switch with no value for conditions, fallthrough only on request.')

T = K.topic(
    slug='go-control', topic='go-control', step=(2, 'The building blocks', 'go-f2', 'Variables, types, control flow, functions, packages and modules.', 'Beginner'),
    title='Operators, if, for and switch', short='Control flow', badge='2.2', minutes=45,
    lead='Do maths and comparisons, choose paths with if and switch, repeat with the one and only for loop, and control loops with break, continue and labels.',
    desc='Go operators, integer division, remainder, if, else, if with short statement, for loop, while loop, range, range over int, break, continue, labels, switch, fallthrough, Go 1.22 loop variable',
    summary='Operators, if, the many shapes of for, range, labels and switch.',
    keywords=['if', 'for', 'switch', 'range', 'break'],
    recap='<p>Go keeps control flow small: if with an optional short statement, one for loop with several shapes, and a switch that never falls through by accident.</p>',
    added='2026-12-03')
