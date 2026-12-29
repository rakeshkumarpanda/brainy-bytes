# Foundations 2.2: operators, if, for, switch, break, continue, labels. Checked against the Go specification (operators
# and precedence, if with a simple statement, for clauses, range, switch with no automatic fall through, fallthrough,
# labeled break and continue) and the Go 1.22 release notes (each loop iteration gets a new variable, range over int).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx, flow
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-control')
K = Kit()

K.lesson('ops', 'Operators', f'''
<h3>Sharing out sweets</h3>
<p>Seven sweets, two children. In real life somebody takes a knife and cuts the last one in half. In a programming language it depends on what you are counting with. If you have whole numbers, then there is no knife. Each child gets 3, and 1 stays on the plate.</p>
<p>This is the first thing about operators in Go that surprises people. <code>7 / 2</code> is 3. Not 3.5. And there is a sign of its own for the sweet on the plate, <code>%</code>, the remainder. <code>7 % 2</code> is 1. Together the two give the whole truth: 3 times 2, and 1 left over, is 7.</p>
{table(['Operator', 'Meaning', 'Example', 'Result'], [
    ['+ - * /', 'Add, subtract, multiply, divide', '7 / 2', '3 (ints cut the decimals)'],
    ['%', 'Remainder', '7 % 2', '1'],
    ['== != < <= > >=', 'Compare', '3 <= 4', 'true'],
    ['&& || !', 'And, or, not', 'age >= 18 && hasID', 'true only if both are true'],
    ['& | ^ &^ << >>', 'Bit operators', '1 << 3', '8'],
    ['+= -= *= /= ++ --', 'Update in place', 'n++', 'a statement, not a value']])}
{fx('Integer division and remainder', 'a = (a / b) * b + a % b', 'For 7 and 2: 7 = 3 * 2 + 1. The remainder takes the sign of a, so -7 % 2 is -1.', key=True)}
<h3>What the remainder is good for</h3>
<p>It seems like a useless leftover from primary school. In programming it is one of the most frequent tools.</p>
<p>Is a number even? Then nothing is left over when dividing by 2, so <code>n % 2 == 0</code>. It is 22 o&rsquo;clock and in five hours the train leaves: <code>(22 + 5) % 24</code> is 3. Somebody has 1,999 paise: <code>1999 / 100</code> is 19 rupees and <code>1999 % 100</code> is 99 paise. Every third line in a table is to be grey: <code>line % 3 == 0</code>. As soon as something goes round in circles, clock, week, colours, think of the percent sign.</p>
<p>If you want 3.5 after all, then at least one of the two has to be a decimal number. <code>7.0 / 2</code> gives 3.5. With variables you go to the exchange counter from the last chapter: <code>float64(a) / float64(b)</code>. Watch out for the order. <code>float64(a / b)</code> comes too late. There the half sweet has already been thrown away, and you get 3.0.</p>
<h3>And, or, and the lazy doorman</h3>
<p>A doorman at a club has two rules. Over 18 and on the list. If somebody is 15, he does not look at the list at all. What for? The answer is no in any case.</p>
<p><code>&amp;&amp;</code> means &ldquo;and&rdquo;, <code>||</code> means &ldquo;or&rdquo;, <code>!</code> means &ldquo;not&rdquo;. Go works with them just like the doorman. From left to right, and as soon as the answer is certain it stops. This is called short circuit, and one uses it on purpose. <code>b != 0 &amp;&amp; a / b &gt; 2</code> is safe. If b is zero, then the division is never carried out. The other way round the program would crash.</p>
<h3>A sign that is not a value</h3>
<p><code>n++</code> adds one. In C one can write it in the middle of a calculation, and generations of students have been tormented with exam questions of what comes out in the end. In Go it stands alone in its line or not at all. One less thing that one can get wrong.</p>
{note('In Go, n++ is a statement. You cannot write x := n++ or use it inside another expression, and there is no ++n.', 'warn')}
''', kw=['operators', 'integer division', 'remainder', 'modulo', 'logical operators', 'short circuit', 'increment'])

K.lesson('if', 'if and else', f'''
<h3>The fork in the path</h3>
<p>You are out walking, and the path forks. On a sign it says, &ldquo;If the river is high: to the left over the bridge. Otherwise: straight on.&rdquo; You look at the river, decide, and take one of the two paths. You never walk both of them.</p>
<p><code>if</code> is this sign. A question that can only be answered with yes or no, and a piece of program for each of the two cases.</p>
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
<h3>Going through the school marks</h3>
<p><code>grade(95)</code>: is 95 at least 90? Yes. Return &ldquo;A&rdquo;, finished. The other questions are not asked any more.</p>
<p><code>grade(80)</code>: at least 90? No. At least 75? Yes. &ldquo;B&rdquo;.</p>
<p><code>grade(20)</code>: no, no, no. So it goes on after the whole block, and there it says &ldquo;Try again&rdquo;.</p>
<p>The order matters. If the question about 50 came first, then everybody with 95 would get a &ldquo;C&rdquo;, since 95 is also at least 50. The strictest question goes to the top. This is a mistake that no compiler finds for you, since the program is perfectly correct. It just does something you did not want.</p>
<h3>Going home early</h3>
<p>Notice that there is no <code>else</code> at the end of <code>grade</code>. That is a habit in Go. If a case is dealt with, one leaves the function at once. So the normal way always stays right at the left margin, and one does not have to read through five nested braces. People who write Go say, &ldquo;Keep the happy path on the left.&rdquo; You will see this everywhere.</p>
<h3>The if with something in front of it</h3>
<p>In main there is a longer line. In front of the question something else is done: the text &ldquo;123&rdquo; is turned into a number, and result and error go into two variables. Only then comes the question of whether the error is nil. The two parts are separated by the sign that is a dot over a comma.</p>
<p>The charm of it is that <code>n</code> and <code>err</code> only exist in this if. After it they are gone. It is like a worktop that one sets up for a moment and folds away again. You will write this line, or one like it, thousands of times: do something, and look at once whether it went well.</p>
{flow('go', 'cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested')}
<h3>What the flowcharts show</h3>
<p>There are four small animations above. In each a box lights up when it is its turn, and the path that was not taken turns pale. Change the values and watch how the path tips over. In the third, with several questions one below the other, choose a value that lies precisely on the limit. 75 for instance. Is 75 enough for a &ldquo;B&rdquo;? With <code>&gt;=</code> yes, with <code>&gt;</code> no. Half of all the mistakes with if sit on such an edge. So always test the edge itself, one below and one above.</p>
''', kw=['if', 'else', 'else if', 'if with short statement', 'early return'])

K.lesson('for', 'for: the only loop', f'''
<h3>Climbing stairs</h3>
<p>You climb stairs. There is a beginning, the bottom step. There is a question before each step: am I at the top yet? And there is something that happens after each one: one higher. Until the answer to the question changes.</p>
<p>A <code>for</code> loop consists of precisely these three things. Where do I begin, how long do I go on, what happens after each round.</p>
{viz('goloop')}
<h3>Watching the question</h3>
<p>The animation begins at 1, goes on as long as i is smaller than 6, and adds 2 each time. Pass 1: i is 1, the sum becomes 1. Pass 2: i is 3, the sum becomes 4. Pass 3: i is 5, the sum becomes 9. Then i is 7. The question is asked once more: is 7 smaller than 6? No. Out.</p>
<p>So the question was asked four times, and the body ran three times. This last question is easily forgotten when counting.</p>
<p>Now set start and end to the same number. The body does not run a single time. This is intended. The question comes before the step, and not after it. A loop over an empty shopping list does nothing, and that is correct.</p>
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
<h3>One word for everything</h3>
<p>Other languages have three or four loops: for, while, do, foreach. Go has only <code>for</code>, and one leaves away what one does not need.</p>
<p>The first in the program has all three parts and adds 1 to 5. 15.</p>
<p>The second has only the question. <code>for n != 1</code>. As long as n is not 1. Here nobody knows beforehand how many rounds there will be. The program plays an old game: if the number is even, halve it, otherwise take it times three plus one. With 27 it takes 111 rounds until one arrives at 1, and on the way the number climbs up above 9,000. Whether one arrives at 1 with every starting number nobody in the world has been able to prove to this day. A four line loop, and mathematicians have been racking their brains over it since 1937.</p>
<p>The third, <code>for i := range 3</code>, counts 0, 1, 2. It is the shortest way of doing something three times. It has existed since Go 1.22.</p>
<h3>Why one begins to count at 0</h3>
<p>0, 1, 2 and not 1, 2, 3. In the beginning everybody finds this strange. Think of a ruler. It does not begin at 1. The number says how far one is away from the beginning. The first element is zero steps away. If you accept this once and for all, then many calculations become simpler, and you will make fewer mistakes by one than those who keep fighting against it.</p>
{flow('go', 'cf-for', 'cf-while', 'cf-dowhile', 'cf-infinite')}
<h3>The loop that never ends</h3>
<p>The fourth of the flowcharts shows a mistake that you will make sooner or later. The body changes nothing about what the question asks. So the answer is always yes, for ever. The fan of your computer gets loud. Press Ctrl and C in the terminal. Then look for which line was supposed to bring you closer to the end, and why it does not.</p>
<p>Sometimes one wants this. A server is meant to wait for visitors for ever. For this there is <code>for</code> with nothing at all behind it.</p>
''', kw=['for loop', 'while loop', 'infinite loop', 'range over int', 'Collatz', 'Go 1.22'])

K.lesson('range', 'range, break, continue and labels', f'''
<h3>Going through the letter box</h3>
<p>You take the post out of the letter box. You do not count, &ldquo;Letter number 0, letter number 1.&rdquo; You take one after the other until none are left. If you come across an advertisement, you put it aside and take the next one. If you find the letter that you have been waiting for, you stop and open it. The rest can wait.</p>
<p><code>range</code> is taking out the post. <code>continue</code> is putting the advertisement aside. <code>break</code> is stopping.</p>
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
<h3>Three little stories in one program</h3>
<p>In the first loop come the fruits, with a number: 0 apple, 1 banana, 2 cherry. <code>range</code> always gives you two things, the place and the thing itself. If you do not need the place, you put an underscore there. You are not allowed to leave it out just like that, otherwise you get only the place. This happens to everybody once: somebody writes <code>for f := range fruits</code>, and is surprised to get 0, 1, 2 instead of apple, banana, cherry.</p>
<p>In the second, 4 comes first. Even, so <code>continue</code>, on to the next. 7 is not even. Print it, and <code>break</code>. 10 and 13 are never looked at.</p>
<p>The thing you get is a copy. If you change <code>f</code>, then nothing changes in the list. If you want to change the list, you need the place: <code>fruits[i] = "mango"</code>.</p>
<h3>Out of two loops at once</h3>
<p>In the third story there is a loop in a loop. It is like searching in an apartment block: for each floor, each door. If you have found the person on the first floor at the third door, you do not want to go on to the second floor.</p>
<p>A simple <code>break</code> only leaves the inner loop. You would be standing in the stairwell and go on to the next floor. So the outer loop gets a name, here <code>outer</code>, and one says <code>break outer</code>. In the program it is looking for two numbers whose product is 2. Row 0 yields only zeros. In row 1, at column 2, it is found, and both loops are finished.</p>
<p>Use labels rarely. Mostly it is nicer to put the search into a function of its own and to leave with <code>return</code>.</p>
{deep('the Go 1.22 loop variable change', '<p>Before Go 1.22, a loop like <code>for i := 0; i &lt; 3; i++</code> had one variable i shared by every pass. Goroutines or closures created in the loop often all saw the final value. From Go 1.22, in modules whose go.mod says go 1.22 or newer, every pass gets its own copy, so each closure sees its own value.</p>')}
<h3>Why this deserves a box of its own</h3>
<p>This old behaviour cost Go people more hours than anything else. Imagine that you give three children a slip each on which it says, &ldquo;Get the thing on the list to which my finger is pointing right now.&rdquo; You go on with your finger. When the children set off, your finger is at the end, and all three bring the same thing. Since version 1.22 each child gets a slip with its own word on it. If you ever read old Go code and see the strange line <code>i := i</code> in a loop, now you know what it was for.</p>
{flow('go', 'cf-foreach', 'cf-nested-loops', 'cf-break', 'cf-continue')}
''', kw=['range', 'break', 'continue', 'labels', 'nested loops', 'loop variable', 'Go 1.22'])

K.lesson('switch', 'switch', f'''
<h3>The sorting machine at the post office</h3>
<p>At the post office parcels run along a belt. Small ones fall into the first chute, medium ones into the second, large ones into the third, and everything that does not fit anywhere is taken out by hand. Each parcel falls into precisely one chute.</p>
<p>One could do it with a long chain of if and else. But if ten times in a row the same thing is being asked, what day is it, then a <code>switch</code> is easier to read.</p>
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
<h3>Going through it with &ldquo;Sun&rdquo;</h3>
<p><code>kind("Sun")</code>: the first case has two values, &ldquo;Sat&rdquo; and &ldquo;Sun&rdquo;. It fits. &ldquo;weekend&rdquo;. Out.</p>
<p><code>kind("Wed")</code>: first case no, second one yes. &ldquo;weekday&rdquo;.</p>
<p><code>kind("Moon")</code>: nothing fits. So <code>default</code>, the man who takes it out by hand. &ldquo;not a day&rdquo;. Do not forget this last case. In real life a &ldquo;Moon&rdquo; always comes at some point.</p>
<h3>A switch without a question</h3>
<p>In the second function there is nothing behind the word switch. Then each case is a question of its own, and the first one that is right wins. The body mass index is weight divided by height squared. 60 kilos at 1.70 metres: 60 / 2.89 is 20.8. Below 18.5? No. Below 25? Yes, &ldquo;normal&rdquo;. At 90 kilos it is 31.1, so neither of the two, &ldquo;over&rdquo;.</p>
<p>Here again the order decides. In the second case it does not say &ldquo;at least 18.5 and below 25&rdquo;. That it is at least 18.5 is already certain, otherwise one would not have come here.</p>
{versus('switch in Go against C and Java', ['Feature', 'C and Java', 'Go'], [
    ['Stop after a case', 'Needs break', 'Automatic'],
    ['Fall into next case', 'Automatic (bug source)', 'Only with fallthrough'],
    ['Several values', 'Several case lines', 'case 1, 2, 3:'],
    ['Conditions as cases', 'No', 'switch with no value']], 'Go switches are safer and shorter.')}
<h3>A trap that Go has taken away</h3>
<p>In C and Java one has to write <code>break</code> at the end of each case. If one forgets it, the parcel falls through the first chute, bounces up again and also falls into the second and the third. There have been real accidents through this. In 1990 a large part of the American long distance telephone network failed for nine hours. The cause was a misplaced break in a program of that kind.</p>
<p>In Go each case ends by itself. If somebody really wants it to go on into the next one, then they have to write it: <code>fallthrough</code>. Many people write Go for years without ever needing it.</p>
{flow('go', 'cf-switch')}
''', kw=['switch', 'case', 'default', 'fallthrough', 'tagless switch', 'BMI'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>if picks a path, for repeats, switch chooses one of many.</p>',
        '<p>if with a short statement, the four shapes of for, range, labels, switch with several values and no value.</p>',
        '<p>Short circuit evaluation, per iteration loop variables, type switches (later chapter), writing loops that always end.</p>',
        '<p>How the compiler turns switches into jump tables or binary search, and loop invariants for proving code correct.</p>')}
{grow('Write if and for.', 'Use range, labels and switch well.', 'Reason about loop correctness.')}
<h3>A second example: the night porter of the Hotel Akropolis</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the Hotel Akropolis in Volos Mr Stavros has been doing the night shift for 22 years. The new owner wants to buy a machine for it, and a young woman, Eleni, is to write down what he does. She sits down next to him with a notebook.</p>
<p>&ldquo;What do you do when somebody comes in?&rdquo; &ldquo;I look at whether they have a key.&rdquo; &ldquo;And if they do?&rdquo; &ldquo;Then good night.&rdquo; &ldquo;And if they do not?&rdquo; &ldquo;Then I look in the book for whether they have a booking.&rdquo; She writes. &ldquo;And if neither?&rdquo; &ldquo;Then I ask whether they are looking for a room. And if they are not looking for one, I ask whether they would like a coffee.&rdquo; She smiles and writes this down too. Four questions, one below the other, and as soon as one fits, the others are no longer asked.</p>
<p>Once an hour he makes a round. &ldquo;From the top to the bottom, each floor, each door. Whether it is closed.&rdquo; &ldquo;And if you find an open one?&rdquo; &ldquo;I close it and go on.&rdquo; &ldquo;And if you smell smoke?&rdquo; He looks at her. &ldquo;Then I do not go on. Then I do not check the next door and not the next floor either. Then I go down and press the button.&rdquo; She underlines this. Leave both loops at once.</p>
<p>On the third floor nobody lives in winter. &ldquo;I leave it out.&rdquo; She writes &ldquo;continue&rdquo;.</p>
<p>At five he sets out the breakfast. 47 guests, tables with six chairs. &ldquo;Seven tables are full,&rdquo; he says, &ldquo;and five are left over.&rdquo; She checks it in her head: 47 divided by 6 is 7, remainder 5. &ldquo;So eight tables.&rdquo; &ldquo;Of course eight. I cannot leave five people standing.&rdquo; In the first version of her program there are seven. She had forgotten to look at the remainder.</p>
<p>The machine arrives. In the first night at four in the morning it makes round after round without a break and does not stop until the battery is empty. In her program it says, &ldquo;As long as it is night.&rdquo; But she had only read the clock once, at the beginning. It was always two o&rsquo;clock. She laughs when she finds it, and Mr Stavros does not understand what is funny.</p>
<p>In spring somebody comes in at three in the morning, a man in a suit, without a key, without a booking, not looking for a room. The machine says, &ldquo;How can I help you?&rdquo; three times. He is just about to go. Mr Stavros comes out of the back room, in which he actually only wanted to fetch his jacket. &ldquo;Coffee?&rdquo; he says. Eleni had left out this line. She had thought that it was not important.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Real programmers write everything in one line.&rdquo; There are people who are proud of a condition with four <code>&amp;&amp;</code> and three <code>||</code> and two brackets. In two months they themselves no longer know what it means. If you have to stop at a condition when reading it aloud, then give it a name: <code>canEnter := age &gt;= 18 &amp;&amp; onList</code>. After that it says <code>if canEnter</code>. This can be understood by a tired person at half past two, and it is always a tired person who has to read it.</p>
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
<p>Write down how you decide in the morning whether you take an umbrella. All the questions, in their real order. Then look at whether there is one that would have to come earlier, and what happens if none of them fits.</p>
<p>Then calculate in your head: <code>17 / 5</code>, <code>17 % 5</code>, <code>float64(17 / 5)</code>. You should get 3, 2 and 3. If you said 3.4 for the last one, then go back to the sweets. There the knife came too late.</p>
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
