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
{talk('When you run a Go program, a small helper called the runtime is built into it. It is like the staff in a busy hotel that you never see: it gives each goroutine a room (its stack), schedules goroutines onto real CPU threads, grows stacks when they get full, and cleans up memory nobody uses any more. That cleaner is the garbage collector, or GC. Knowing how these work helps you write programs that are fast and calm under heavy load.')}
{table(['Part', 'Job', 'Fact'], [
    ['Scheduler', 'Runs many goroutines on a few OS threads', 'G, M and P model. GOMAXPROCS Ps, one per usable CPU by default'],
    ['Stacks', 'Memory for local variables of each goroutine', 'Start at a few KB and grow by copying when needed'],
    ['Allocator', 'Hands out heap memory', 'Size classes and per P caches keep it fast'],
    ['Garbage collector', 'Frees heap memory that is no longer reachable', 'Concurrent mark and sweep, Green Tea by default since Go 1.26'],
    ['Maps', 'Hash tables', 'Swiss table design since Go 1.24']])}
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
''', kw=['runtime', 'scheduler', 'goroutine stacks', 'allocator', 'NumGoroutine'])

K.lesson('gc', 'How the garbage collector works', f'''
{talk('Imagine a school after an event, with chairs everywhere. The cleaner starts from the doors and follows every path people still use, putting a sticker on each chair someone is sitting in. Chairs without a sticker are taken away. The Go GC does the same with memory. It starts from roots, such as global variables and the stacks of goroutines, follows every pointer, and marks what it reaches. Everything not marked is garbage. It works alongside your program, pausing it only for very short moments.')}
{viz('gogc')}
{table(['Knob', 'Default', 'Effect'], [
    ['<code>GOGC</code>', '100', 'Collect again when the heap grows by this percent over the live heap. 200 means less GC and more memory.'],
    ['<code>GOMEMLIMIT</code>', 'off', 'A soft memory cap (Go 1.19). The GC works harder near it.'],
    ['<code>GODEBUG=gctrace=1</code>', 'off', 'Print one line per GC cycle with times and heap sizes.'],
    ['<code>GOEXPERIMENT=nogreenteagc</code>', 'not set', 'Build without Green Tea in Go 1.26. Expected to be removed in Go 1.27.']])}
{note('Green Tea, the default GC since Go 1.26, scans memory in groups that sit close together instead of jumping from object to object. The Go team reports 10 to 40 percent less GC overhead in programs that use the GC heavily.', 'tip')}
''', kw=['garbage collector', 'tri colour', 'mark and sweep', 'GOGC', 'GOMEMLIMIT', 'Green Tea'])

K.lesson('heap', 'Measuring the heap and the GC target', f'''
{talk('The GC decides when to run with a simple rule. After a cycle, if the live heap is L megabytes, the next cycle starts when the heap reaches L times one plus GOGC over 100. With GOGC at 100 and 50 MB live, the next GC starts at about 100 MB. Fewer allocations mean fewer cycles, which is why reducing garbage is the most powerful way to make Go programs faster. runtime dot ReadMemStats lets a program look at its own memory.')}
{eq('heap target = live heap &times; (1 + GOGC / 100)')}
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
''', kw=['heap target', 'ReadMemStats', 'TotalAlloc', 'NumGC', 'GOGC formula'])

K.lesson('escape', 'Escape analysis: stack or heap', f'''
{talk('Not every value lands on the heap. The compiler checks each variable: if it can never be used after its function returns, it lives on the stack, which is free to clean. If a pointer to it leaves the function, or it goes into an interface that may be kept, it escapes to the heap. You can ask the compiler to explain its choices with go build minus gcflags equals minus m.')}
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
''', kw=['escape analysis', 'gcflags -m', 'stack', 'heap', 'moved to heap'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Know that Go has a GC and goroutines are cheap.</p>',
        '<p>Read GOGC and GOMEMLIMIT, use ReadMemStats, understand stack versus heap.</p>',
        '<p>Use -gcflags=-m and heap profiles to cut allocations, tune GOMEMLIMIT in containers.</p>',
        '<p>Read gctrace and execution traces, understand the scheduler and write barriers, follow runtime proposals.</p>')}
{grow('Trust the runtime.', 'Measure memory.', 'Shape allocations on purpose.')}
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
