# Under the hood 1.1: the runtime and garbage collector. Checked against the Go GC guide (go.dev/doc/gc-guide:
# concurrent tri colour mark and sweep, write barrier, GOGC default 100, GOMEMLIMIT from Go 1.19, heap target
# formula), the Go 1.26 release notes (Green Tea GC on by default, 10 to 40 percent less GC overhead in GC heavy
# programs, opt out GOEXPERIMENT=nogreenteagc expected to go in Go 1.27, heap base randomisation), the runtime docs
# (goroutine stacks start small and grow by copying, NumGoroutine, ReadMemStats, GODEBUG=gctrace=1), the Go 1.24
# notes (Swiss table maps) and the compiler flag -gcflags=-m for escape analysis. Runs are real Go 1.27.4 runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-runtime')
K = Kit()

K.lesson('runtime', 'What the Go runtime does for you', f'''
<h3>The people below deck</h3>
<p>You are on a ferry. You see the sea, the coffee bar, and somebody who checks your ticket. You do not see the twelve people below deck. One keeps the engines running. One distributes the electricity. One pumps out water that has got in. If they do their work well, you never think of them. If one of them stops, then you notice it at once.</p>
<p>In every Go program there are such people. They are called the runtime. Nobody has to install them, they are built into the file, and this is the reason why even a tiny program is more than a megabyte in size. They start before your <code>main</code> and do four things. They distribute the goroutines onto the processors. They give each goroutine a place for its variables. They hand out memory. And they collect what nobody needs any longer.</p>
{table(['Part', 'Job', 'Fact'], [
    ['Scheduler', 'Runs many goroutines on a few OS threads', 'G, M and P model. GOMAXPROCS Ps, one per usable CPU by default'],
    ['Stacks', 'Memory for local variables of each goroutine', 'Start at a few KB and grow by copying when needed'],
    ['Allocator', 'Hands out heap memory', 'Size classes and per P caches keep it fast'],
    ['Garbage collector', 'Frees heap memory that is no longer reachable', 'Concurrent mark and sweep, Green Tea by default since Go 1.26'],
    ['Maps', 'Hash tables', 'Swiss table design since Go 1.24']])}
<h3>The scheduler and its three letters</h3>
<p>There are three letters which come up in every article. G is a goroutine, a piece of work. M is a thread of the operating system, a worker. P is a permit to work, and there are as many of these as the computer has cores. An M needs a P in order to execute a G.</p>
<p>If a goroutine is waiting for something, a channel or the network, then it is put aside, and the worker takes the next one straight away. If a P has nothing left to do, then it goes to a neighbour and takes half of their pile. This is called work stealing, and it is meant kindly.</p>
{gorun('goroutines', """
package main

import (
	"fmt"
	"runtime"
	"sync"
)

func main() {
	fmt.Println("start:", runtime.NumGoroutine())
	var wg sync.WaitGroup
	stop := make(chan struct{})
	for i := 0; i < 10000; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			<-stop
		}()
	}
	fmt.Println("parked:", runtime.NumGoroutine())
	close(stop)
	wg.Wait()
	fmt.Println("end:", runtime.NumGoroutine() <= 2)
}
""", {10: 'Only main is running.',
      13: 'Ten thousand goroutines. Each starts with a tiny stack.',
      17: 'Each one waits on a channel, costing no CPU.',
      20: 'All parked, plus main.',
      21: 'Closing the channel wakes every waiting goroutine.'}, title='Ten thousand goroutines are cheap')}
<h3>Ten thousand of them</h3>
<p><code>start: 1</code>, only main. Then 10,000 are started, and each one waits for the channel to be closed. <code>parked: 10001</code>. They cost nearly nothing while they wait. No processor time at all, and a few kilobytes of memory each. Together about 25 megabytes.</p>
<p>A thread of the operating system reserves up to 8 megabytes. 10,000 of them would be a problem on many machines. This is the difference on which the whole reputation of Go is built.</p>
<p>Then the channel is closed, all of them wake up, all go home, and <code>end: true</code>. If at this point there were still 10,000, then you would have a leak. <code>runtime.NumGoroutine()</code> is therefore the first number that belongs in your monitoring. It should go up and down with the traffic. If it only goes up, somebody is waiting for something that will never come.</p>
<h3>A stack that grows</h3>
<p>Each goroutine starts with 2 kilobytes for its variables. If this becomes too tight, because functions call each other very deeply, then the runtime fetches a place twice as large, copies everything over, corrects all the pointers, and carries on. You do not notice any of it. With a gigabyte it stops and says <code>stack overflow</code>. This is mostly a function which calls itself and has forgotten when to stop.</p>
<h3>What does it see of the machine</h3>
<p>With <code>runtime.GOMAXPROCS(0)</code> you can ask how many permits there are to work, without changing anything. On a laptop with 8 cores it says 8. In a container that is limited to 2 it says 2 since Go 1.25.</p>
<p>If your program only calculates, then 8 goroutines are as good as 8,000. More than 8 cannot calculate at the same time. If it is waiting, then 8,000 are fine. This is the calculation which stands behind every worker pool. So before you write a number in a program, ask, &ldquo;Is it calculating or waiting?&rdquo; And then do not write the number, but take it from the machine.</p>
''', kw=['runtime', 'scheduler', 'goroutine stacks', 'allocator', 'NumGoroutine'])

K.lesson('gc', 'How the garbage collector works', f'''
<h3>In the evening at the nursery</h3>
<p>At six the last child has been collected. Toys are lying everywhere. Which of them may be put away? The teacher does not ask, &ldquo;What is not needed any more?&rdquo; That is hard to say. She asks the other way round. What is still being held? She begins with what is certain: the exhibition on the windowsill, the building site with the sign &ldquo;please leave this&rdquo;. Whatever belongs to these stays. Whatever is connected with it by a string also stays. Everything else goes into the box.</p>
<p>The garbage collector does precisely this. It starts with what is certain, global variables and the variables of the functions that are running at the moment. These are called roots. From there it follows each pointer. Whatever it reaches is alive. Whatever it does not reach nobody can ever use again, since there is no path to it any more.</p>
{viz('gogc')}
<h3>White, grey and black</h3>
<p>In the animation there are eight objects, A to H. At first all of them are white, &ldquo;I do not know yet&rdquo;. The roots are A and H, they turn grey, &ldquo;alive, but I have not looked yet at what it is pointing to&rdquo;. Then it takes A. A points to B and C, they become grey. A has been dealt with, it turns black. H points to nothing. B leads to D, C to nothing, D to F.</p>
<p>When there is no grey one left, it is finished. E and G are still white. And now look at the arrows: E points to G and G to E. Each of them is being pointed to! But nobody from outside gets to them. Two toys that are tied to each other and lying in a corner. In languages that only count how many arrows point to something, such a pair stays for ever. Here it is gone.</p>
<p>Make E a root and both survive. Take the arrow from D to F away, and F goes as well.</p>
<h3>At the same time as your program</h3>
<p>The remarkable thing is that during all of this your program carries on running. It moves things about while somebody is looking at what is needed. For this there is a small guard, the write barrier. If you move a pointer while the marking is going on, it notes it down, so that nothing is overlooked.</p>
<p>Quite without a pause it does not work. Twice per round everything stops for a moment, mostly for less than a tenth of a thousandth of a second. In a web request nobody can feel this. What one does feel is the work beside it. While it is being cleaned up, about a quarter of the processor power is lent to the cleaning.</p>
{table(['Knob', 'Default', 'Effect'], [
    ['<code>GOGC</code>', '100', 'Collect again when the heap grows by this percent over the live heap. 200 means less GC and more memory.'],
    ['<code>GOMEMLIMIT</code>', 'off', 'A soft memory cap (Go 1.19). The GC works harder near it.'],
    ['<code>GODEBUG=gctrace=1</code>', 'off', 'Print one line per GC cycle with times and heap sizes.'],
    ['<code>GOEXPERIMENT=nogreenteagc</code>', 'not set', 'Build with the older collector instead of Green Tea. Still accepted by Go 1.27, but meant only for a while.']])}
<h3>The two screws</h3>
<p>There are two that you should know. <code>GOGC</code> says how much rubbish may pile up. <code>GOMEMLIMIT</code> says how much there may be in total. In the next lesson we calculate with them. With <code>GODEBUG=gctrace=1</code> you can watch: a line for each round.</p>
{note('Green Tea, the default GC since Go 1.26, scans memory in groups that sit close together instead of jumping from object to object. The Go team reports 10 to 40 percent less GC overhead in programs that use the GC heavily.', 'tip')}
''', kw=['garbage collector', 'tri colour', 'mark and sweep', 'GOGC', 'GOMEMLIMIT', 'Green Tea'])

K.lesson('heap', 'Measuring the heap and the GC target', f'''
<h3>When is the rubbish taken out</h3>
<p>In a shared flat there are two sorts of people. Some take the rubbish out as soon as there is something in the bin. The kitchen is always clean, and they spend their life on the stairs. Others wait until one can no longer get to the fridge. Go has chosen something in the middle, and it is a surprisingly simple rule: take it out when it has doubled.</p>
<p>After each round one knows how much is really in use. Say 50 megabytes. With GOGC at 100, up to 100 percent on top may collect, so 50 more. The next round begins at 100.</p>
{eq('heap target = live heap &times; (1 + GOGC / 100)')}
<h3>Calculating with it</h3>
<p>50 megabytes and GOGC 100: 50 times 2 makes 100. With GOGC 200: 50 times 3, so 150. Fewer rounds, more memory. With GOGC 50: 75, and more rounds. (To be precise, the variables of the goroutines are also counted in, but for an estimate this is enough.)</p>
<p>How often does this mean? If your program produces 500 megabytes of rubbish per second, then with 100 it needs a round for every 50 megabytes, so ten times per second. With 200 only five times. And if you halve the rubbish, then also five times, without needing more memory for it. This is why the next chapter is nearly only about making less rubbish.</p>
<p>There is a trap when the program is very small. With 4 megabytes in use a round comes every 4 megabytes. This can be 100 per second. So Go does not go below a minimum of 4 megabytes, and whoever has a small and very busy service sometimes sets GOGC to 400 and has their peace.</p>
{gorun('memstats', """
package main

import (
	"fmt"
	"runtime"
)

var keep [][]byte

func main() {
	var before, after runtime.MemStats
	runtime.ReadMemStats(&before)

	for i := 0; i < 200; i++ {
		b := make([]byte, 1<<20)
		if i%50 == 0 {
			keep = append(keep, b)
		}
	}
	runtime.ReadMemStats(&after)

	allocated := (after.TotalAlloc - before.TotalAlloc) >> 20
	fmt.Println("allocated about", allocated, "MB")
	fmt.Println("GC cycles ran:", after.NumGC > before.NumGC)
	fmt.Println("kept slices:", len(keep))
}
""", {12: 'Take a snapshot of memory counters.',
      14: '200 slices of 1 MiB each.',
      16: 'Keep only 4 of them alive. The rest become garbage at once.',
      22: 'TotalAlloc counts every byte ever allocated.',
      24: 'The GC ran during the loop to clean the garbage.'}, title='Watching allocations and GC cycles')}
<h3>200 boxes of which 4 are kept</h3>
<p>The program orders one megabyte 200 times. It keeps every fiftieth, the rest is rubbish immediately.</p>
<p><code>allocated about 200 MB</code>. This is <code>TotalAlloc</code>, a meter that only goes up, like the mileage in a car. It does not say how much is in use now. For this there is <code>HeapAlloc</code>. Confusing the two is a classic. &ldquo;My program needs 40 gigabytes!&rdquo; No, it has ordered 40 gigabytes in the course of a day, and given nearly all of it back.</p>
<p><code>GC cycles ran: true</code>, it was cleaned up in between. And <code>kept slices: 4</code>. 4 megabytes are really in use.</p>
<h3>Two numbers for the display on the wall</h3>
<p>Two values from the runtime belong in your monitoring. The first is the memory in use after each round. This is the ground on which everything stands. If this line rises over days, then something is growing that nobody takes out. The peaks above it do not matter, they are only rubbish that is waiting.</p>
<p>The second is the share of processor time that goes to cleaning up. 2 to 5 percent is ordinary. With 25 the program is working for its own rubbish. Then the next chapter is worth it for you. If you do not have a display yet, <code>GODEBUG=gctrace=1</code> prints the share in every line, it is the percent sign near the front.</p>
''', kw=['heap target', 'ReadMemStats', 'TotalAlloc', 'NumGC', 'GOGC formula'])

K.lesson('escape', 'Escape analysis: stack or heap', f'''
<h3>On the desk or into the archive</h3>
<p>You are working out something on a slip of paper. When you have finished, you throw it away. It never leaves your desk. Something else you write down and give to a colleague. This slip has to go somewhere where it will still be there when you have long gone home.</p>
<p>For variables there are also two places. The stack is the desk of the function. When it has finished, everything on it is wiped away in one go, it costs nothing. The heap is the archive. What lies there stays until the garbage collector has established that nobody needs it any more.</p>
<p>Who decides which of them it is? Not you, and not the word <code>new</code> either. The compiler does. It looks at whether somebody could still need the thing after the function has ended. If yes, it goes to the heap. One says, &ldquo;It escapes.&rdquo;</p>
{gomodule('escape', {'go.mod': 'module example.com/esc\n\ngo 1.27\n', 'main.go': """
package main

import "fmt"

type Point struct{ X, Y int }

func copyOut() Point {
	p := Point{1, 2}
	return p
}

func pointerOut() *Point {
	p := Point{3, 4}
	return &p
}

func sum(n int) int {
	s := make([]int, n)
	t := 0
	for i := range s {
		t += i
	}
	return t
}

func main() {
	a := copyOut()
	b := pointerOut()
	fmt.Println(a.X, b.X, sum(10))
}
"""}, cmd=(('go', 'build', '-gcflags=-m', '.'),), notes={'main.go': {
    8: 'Returned as a copy, so p can stay on the stack.',
    13: 'A pointer leaves the function, so p moves to the heap.',
    18: 'It does not escape: it never leaves sum, and since Go 1.25 the compiler can keep small slices of variable size on the stack.',
    29: 'Values passed to fmt.Println go into interfaces and escape.'}},
    title='go build -gcflags=-m explains each decision (real output)')}
<h3>Reading what the compiler says</h3>
<p><code>-gcflags=-m</code> makes it talk. The most important line is <code>./main.go:13:2: moved to heap: p</code>. In <code>pointerOut</code> a pointer to p is returned. The function is over, but somebody outside holds a pointer to it. So p must not lie on the desk.</p>
<p>In <code>copyOut</code> there is the same Point, but it is returned as a copy. For this one there is no line. It stays. Two functions that look nearly the same, and one of them makes work for the garbage collector and the other does not.</p>
<p><code>make([]int, n) does not escape</code>. The slice in <code>sum</code> never leaves the function.</p>
<p>And then something that surprises many people. <code>a.X escapes to heap</code>. Only because it was printed! <code>fmt.Println</code> takes <code>any</code>, and in order to put a number into an <code>any</code>, a place outside is often needed. In an innermost loop with a million rounds this counts. In all the other places it does not matter at all.</p>
<h3>&ldquo;Pointers are faster&rdquo;</h3>
<p>You will hear this sentence. &ldquo;Pass a pointer, then nothing has to be copied.&rdquo; For a struct with three numbers a copy costs one billionth of a second. The pointer possibly costs a place on the heap, 25 billionths, and later the cleaning. So for small things take the copy. For large ones, from perhaps a few hundred bytes, or if the function has to change something, take the pointer. And if it is important, then do not argue about it. Measure.</p>
''', kw=['escape analysis', 'gcflags -m', 'stack', 'heap', 'moved to heap'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Know that Go has a GC and goroutines are cheap.</p>',
        '<p>Read GOGC and GOMEMLIMIT, use ReadMemStats, understand stack versus heap.</p>',
        '<p>Use -gcflags=-m and heap profiles to cut allocations, tune GOMEMLIMIT in containers.</p>',
        '<p>Read gctrace and execution traces, understand the scheduler and write barriers, follow runtime proposals.</p>')}
{grow('Trust the runtime.', 'Measure memory.', 'Shape allocations on purpose.')}
<h3>A container that keeps being killed</h3>
<p>A service runs with a limit of 512 megabytes. Normally 220 are in use. Each day around noon it is killed, &ldquo;out of memory&rdquo;. Everybody is looking for a leak.</p>
<p>Calculate. 220 in use, GOGC 100, so the next round at 440. At noon there is a bit more going on, 270 are in use. The next round would only be at 540. But 512 is the end. The program is killed just before it would have cleaned up. There is no leak. It is only the rule with the doubling, which does not know that there is a wall.</p>
<p><code>GOMEMLIMIT=460MiB</code>. Now it knows about the wall. When it comes near it, it cleans up earlier, even if it has not doubled yet. The service has been running since then. One line of settings.</p>
<p>But watch out: if 470 are really in use, then this does not help. Then it cleans up without a pause, finds nothing, and the program crawls. In that case more memory is needed or less data.</p>
<h3>A second example: the hiking hut of Pema Wangdi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At 3,800 metres in Bhutan Pema Wangdi runs a hut for walkers. 40 beds, 6 people who help. Hardly any of the guests knows how many there are. They see soup and dry blankets.</p>
<p>The helpers do not belong to a guest. When somebody is sitting there waiting for their tea to get cold, nobody stands beside them. The helper has long been with the next one. If one of them has nothing to do, they go to whoever has the longest list and take half of it. Nobody has to say anything. In the past each guest had their own porter who waited for them. With 40 guests there were 40 porters in the kitchen, and there was no room to cook.</p>
<p>Each evening somebody has to look at what is lying about. Rucksacks, ropes, bottles. In the first year Pema asked for each thing, &ldquo;Does anybody still need this?&rdquo; It took two hours, and half of the people were asleep. Now he goes from bed to bed. Whoever is lying here has a rucksack. On the rucksack there hangs a jacket. In the jacket there is a key to box 9. In box 9 there are crampons. All of this stays. When he is through all of the beds, he takes what he did not come across. Once there were two sticks tied together with a string. &ldquo;Each belongs to the other,&rdquo; said the new helper. &ldquo;And who do both belong to?&rdquo; asked Pema. To nobody. They had been standing there since May.</p>
<p>He does this while the guests are still up. If one of them moves something from one bed to another in this time, then they put a small stone on it, so that he does not miss it.</p>
<p>How often does he do it? &ldquo;When there is twice as much as after the last time.&rdquo; On quiet days this is once a week, during the festival twice a day. It worked well for years. Then came a group with 60 rucksacks. The room is only so large. Twice as much would have been 120, and 100 fit in. On the second evening the door no longer opened. Since then there has been a red line on the wall at 85. When the pile reaches it, it is cleared, whether it has doubled or not.</p>
<p>There are slates on the tables. Guests write their scores on them when they play cards, and in the evening one wipe with a cloth is enough. Whoever wants to keep something, an address for instance, gets a card, and the card goes into the box at the entrance. One guest always had cards given to them, even for the scores. &ldquo;To be on the safe side.&rdquo; In the spring Pema sorted 300 cards with the results of games of cards whose players nobody knew any more.</p>
<h3>A wrong belief</h3>
<p>&ldquo;With a garbage collector there are no memory leaks.&rdquo; It takes away what nobody can reach any more. But if you put something into a global map every time a user logs in and never take it out, then it can be reached. The teacher sees a sign, &ldquo;please leave this&rdquo;, and leaves it. It is the most frequent kind of leak in Go, together with goroutines that wait for ever. Every map that grows needs somebody who also takes things out.</p>
{task('target', 'e', 'Compute the GC target', '<p>Complete <code>target</code> using the formula <code>live * (1 + gogc/100)</code> so the program prints <code>100 150 75</code>.</p>', """
package main

import "fmt"

func target(live, gogc int) int {
	return live
}

func main() {
	fmt.Println(target(50, 100), target(50, 200), target(50, 50))
}
""", """
package main

import "fmt"

func target(live, gogc int) int {
	return live + live*gogc/100
}

func main() {
	fmt.Println(target(50, 100), target(50, 200), target(50, 50))
}
""", '100 150 75\n', 'live + live*gogc/100 keeps everything in whole numbers.')}
''', kw=['beginner', 'expert', 'GC target'])

K.lesson('recap', 'Chapter summary', f'''
<p>Draw five boxes on a sheet, with arrows between them. Two of them are pointing only at each other. Mark one box as a root, and go through it in three colours. Which remain white?</p>
<p>Then calculate: 80 megabytes are in use, GOGC is at 100, the container has a limit of 150. When would the next round come? What happens before that? Which setting do you need, and which value would you choose?</p>
{recap([
    '<b>Runtime</b>: scheduler (G, M, P), growable goroutine stacks, allocator, GC, Swiss table maps.',
    '<b>GC</b>: concurrent tri colour mark and sweep from roots. Cycles are fine. Green Tea by default in Go 1.26.',
    '<b>Target</b>: live &times; (1 + GOGC/100). GOGC=100 by default, GOMEMLIMIT for a soft cap.',
    '<b>Escape analysis</b> keeps values on the stack when it can. -gcflags=-m shows why.',
    '<b>Faster programs</b> make less garbage.'],
    'Under the hood 1.2: performance.')}
''', kw=['summary'])

K.quiz('e', 'What does the garbage collector free?', ['All memory', 'Heap memory that is no longer reachable', 'Stacks only', 'Files'], 1, 'Unreachable.', 'Found by marking from roots.')
K.quiz('e', 'Default GOGC?', ['50', '100', '200', '0'], 1, '100.', 'Heap may double before the next cycle.')
K.quiz('e', 'Which GC became default in Go 1.26?', ['Boehm', 'Green Tea', 'ZGC', 'Reference counting'], 1, 'Green Tea.', '10 to 40 percent less GC overhead in GC heavy programs.')
K.quiz('e', 'Where do local values that never leave a function usually live?', ['Heap', 'Stack', 'Disk', 'Registers only'], 1, 'Stack.', 'Free to clean.')
K.quiz('m', 'Two objects point only to each other and nothing else points to them. Freed?', ['Never', 'Yes, cycles are not a problem for tracing GC', 'Only with GOGC=off', 'Only at exit'], 1, 'Unreachable.', 'Unlike reference counting.')
K.quiz('m', 'Which flag shows escape analysis?', ['-race', '-gcflags=-m', '-v', '-cover'], 1, 'Compiler flag.', 'Prints moved to heap.')
K.quiz('m', 'What does GOMEMLIMIT set?', ['Max goroutines', 'A soft limit on total Go memory', 'Stack size', 'CPU count'], 1, 'Go 1.19.', 'Useful in containers.')
K.quiz('m', 'Returning &p from a function makes p?', ['Stay on the stack', 'Escape to the heap', 'A compile error', 'A global'], 1, 'Escapes.', 'It must outlive the call.')
K.quiz('h', 'Live heap 80 MB, GOGC=50. Next GC at about?', ['80 MB', '120 MB', '160 MB', '40 MB'], 1, '80 &times; 1.5.', 'Lower GOGC means more frequent GC.')
K.quiz('h', 'Why does the GC need a write barrier?', ['Speed', 'The program changes pointers while marking runs, and the barrier keeps marking correct', 'For files', 'For maps'], 1, 'Concurrent marking.', 'Prevents a black object hiding a white one.')
K.quiz('x', 'Interview: how would you reduce GC pressure in a hot service?', ['Turn GC off', 'Profile allocations, preallocate, reuse buffers, avoid needless pointers and interfaces, tune GOGC or GOMEMLIMIT', 'Add more goroutines', 'Use more maps'], 1, 'Less garbage.', 'Measure with pprof first.')

K.calc('e', 'Live heap 50 MB, GOGC 100. Next GC target in MB?', '100', '50 &times; 2.', ['1 + 100/100 = 2.', '50 &times; 2.', eq('100 MB')], check=100)
K.calc('e', 'Same live heap, GOGC 200. Target?', '150', '50 &times; 3.', ['1 + 2 = 3.', '50 &times; 3.', eq('150 MB')], check=150)
K.calc('m', 'The memstats loop allocates 200 slices of 1 MiB. MiB allocated?', '200', 'Count times size.', ['200 &times; 1 MiB.', 'Only 4 are kept.', eq('200 MiB')], check=200)
K.calc('m', 'How many slices does the loop keep (i % 50 == 0 for i from 0 to 199)?', '4', '0, 50, 100, 150.', ['Multiples of 50 below 200.', 'Four of them.', eq('4')], check=4)
K.calc('h', 'In the gogc demo, 8 objects, roots A and H, and E and G only point to each other. How many are freed?', '2', 'Unreachable ones.', ['From A: B, C, D, F.', 'H alone.', 'E and G are unreachable.', eq('2 freed')], check=2)
K.calc('h', 'GC overhead is 30 percent of CPU. Green Tea cuts GC overhead by 20 percent of that. New GC share in percent?', '24', '30 &times; 0.8.', ['20 percent of 30 is 6.', '30 &minus; 6.', eq('24%')], check=24)

K.must('Runtime parts', 'Scheduler G M P, growable stacks, allocator, concurrent GC, Swiss table maps (1.24).')
K.must('GC', 'Tri colour mark from roots, then sweep. Write barrier during marking. Green Tea default in 1.26.')
K.must('Tuning', 'GOGC=100 default, target = live &times; (1 + GOGC/100). GOMEMLIMIT soft cap. GODEBUG=gctrace=1.')
K.must('Memory views', 'runtime.ReadMemStats (TotalAlloc, HeapAlloc, NumGC), runtime.NumGoroutine, heap profiles.')
K.must('Escape', 'go build -gcflags=-m. Returned pointers, values put in interfaces and variables captured by goroutines escape.')

T = K.topic(
    slug='go-runtime', topic='go-runtime', step=(1, 'Under the hood', 'go-p1', 'The runtime, the GC and performance.', 'Expert'),
    title='The runtime and garbage collector', short='Runtime and GC', badge='1.1', minutes=45,
    lead='Look inside the Go runtime: cheap goroutines, growing stacks, the tri colour garbage collector and its Green Tea upgrade, the GOGC and GOMEMLIMIT knobs, and escape analysis that keeps values on the stack.',
    desc='Go runtime, scheduler GMP, goroutine stacks, garbage collector tri colour mark sweep, write barrier, Green Tea GC Go 1.26, GOGC GOMEMLIMIT heap target, ReadMemStats, escape analysis gcflags -m, Swiss table maps',
    summary='The Go runtime, the garbage collector, GC tuning and escape analysis.',
    keywords=['runtime', 'garbage collector', 'GOGC', 'Green Tea', 'escape analysis'],
    recap='<p>The runtime schedules goroutines and cleans memory. Less garbage means fewer GC cycles and faster programs.</p>',
    added='2026-12-04')
