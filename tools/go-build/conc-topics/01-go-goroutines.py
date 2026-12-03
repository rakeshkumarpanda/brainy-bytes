# Concurrency 1.1: goroutines. Checked against the Go specification (go statements), Effective Go (goroutines,
# concurrency is not parallelism), the runtime package docs (GOMAXPROCS, NumGoroutine, NumCPU), the sync package docs
# (WaitGroup, and WaitGroup.Go added in Go 1.25), the Go 1.25 release notes (container aware GOMAXPROCS) and the Go
# 1.14 release notes (asynchronous preemption). Scheduler details from runtime/proc.go (G, M and P, local run queues
# of 256, work stealing) and the Go blog posts on the scheduler.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-goroutines')
K = Kit()

K.lesson('what', 'Goroutines: many things at once', f'''
{talk('A goroutine is a function running on its own, alongside the rest of your program. You start one by writing go before a function call. Think of a restaurant kitchen: one chef can start the rice, then chop vegetables while it cooks, then stir the curry. Nothing waits idle. Goroutines are very cheap, they start with a stack of about 2 kilobytes, so a Go server can run hundreds of thousands of them, one for every user connected.')}
{gorun('first', """
package main

import (
	"fmt"
	"time"
)

func cook(dish string, minutes int) {
	time.Sleep(time.Duration(minutes) * 10 * time.Millisecond)
	fmt.Println(dish, "is ready")
}

func main() {
	go cook("rice", 3)
	go cook("curry", 2)
	cook("salad", 1)
	time.Sleep(40 * time.Millisecond)
	fmt.Println("all served")
}
""", {14: 'go starts cook in a new goroutine and moves on at once.',
      16: 'This one runs in main itself. Salad (10 ms) is ready first even though it started last.',
      17: 'A crude wait so the others can finish. The next lesson shows the right way.',
      18: 'Everything took about 50 ms, not 60, because the dishes cooked at the same time.'})}
{note('When main returns, the program ends, even if other goroutines are still running. They are not waited for.', 'warn')}
''', kw=['goroutine', 'go statement', 'concurrency', 'lightweight thread', 'main exits'])

K.lesson('wait', 'Waiting with sync.WaitGroup', f'''
{talk('Sleeping and hoping is not a plan. A WaitGroup is a counter of jobs still running, like a teacher counting heads before the school bus leaves. Add one before you start each goroutine, the goroutine calls Done when it finishes, and Wait blocks until the count is back to zero. Since Go 1.25 there is a shortcut, wg dot Go, that does the add, the go and the done for you.')}
{gorun('waitgroup', """
package main

import (
	"fmt"
	"sync"
)

func fetch(id int, sizes []int, wg *sync.WaitGroup) {
	defer wg.Done()
	sizes[id] = (id + 1) * 100
}

func main() {
	var wg sync.WaitGroup
	sizes := make([]int, 4)
	for i := range 4 {
		wg.Add(1)
		go fetch(i, sizes, &wg)
	}
	wg.Wait()
	fmt.Println(sizes)
}
""", {8: 'Pass the WaitGroup as a pointer. A copy would have its own counter.',
      9: 'Done when the function returns, even on an early return.',
      10: 'Each goroutine writes only its own slot, so there is no conflict.',
      17: 'Add before go, never inside the goroutine.',
      20: 'Wait blocks until all four called Done.'})}
{gorun('wggo', """
package main

import (
	"fmt"
	"sync"
)

func main() {
	var wg sync.WaitGroup
	results := make([]string, 3)
	for i, city := range []string{"Pune", "Delhi", "Chennai"} {
		wg.Go(func() {
			results[i] = "weather for " + city
		})
	}
	wg.Wait()
	fmt.Println(results)
}
""", {12: 'Go 1.25: wg.Go(f) runs f in a goroutine and counts it. No Add or Done to forget.',
      13: 'Since Go 1.22 each loop pass has its own i and city, so this is safe.'})}
''', kw=['sync.WaitGroup', 'Add', 'Done', 'Wait', 'WaitGroup.Go', 'Go 1.25'])

K.lesson('sched', 'How Go runs goroutines', f'''
{talk('Your computer has a few CPU cores, but you may have thousands of goroutines. The Go scheduler shares them out. It uses three parts: G for a goroutine, M for a real operating system thread, and P for a processor slot that holds a queue of goroutines ready to run. There are GOMAXPROCS Ps, normally one per core. Each P runs one goroutine at a time and switches when it waits or has run long enough. An idle P steals work from a busy one. Play with the numbers below.')}
{viz('gosched')}
{table(['Part', 'What it is', 'How many'], [
    ['G', 'A goroutine: its stack and where it is in the code', 'as many as you start'],
    ['M', 'An operating system thread that runs Go code', 'grows when goroutines block in system calls'],
    ['P', 'A processor slot with a local run queue (up to 256 goroutines)', 'GOMAXPROCS, default = CPU cores'],
    ['Global run queue', 'Overflow queue shared by all Ps', 'one']])}
{gorun('runtime', """
package main

import (
	"fmt"
	"runtime"
	"sync"
)

func main() {
	fmt.Println("cores:", runtime.NumCPU() > 0)
	var wg sync.WaitGroup
	for range 100 {
		wg.Add(1)
		go func(wg *sync.WaitGroup) {
			defer wg.Done()
		}(&wg)
	}
	fmt.Println("goroutines started, more than 1 running:", runtime.NumGoroutine() >= 1)
	wg.Wait()
	runtime.GC()
	fmt.Println("after Wait:", runtime.NumGoroutine())
}
""", {10: 'NumCPU is the number of logical cores. The exact number depends on your computer.',
      12: 'Start 100 goroutines. Even 100000 would be fine.',
      18: 'NumGoroutine counts the live goroutines, including main.',
      21: 'Only main is left.'})}
{deep('preemption and containers', '<p>Since Go 1.14 the runtime can interrupt a goroutine that runs a tight loop for more than about 10 ms, so one busy goroutine cannot freeze a P. Since Go 1.25, on Linux, GOMAXPROCS also respects the CPU limit of the container (cgroup), so a pod limited to 2 CPUs gets 2 Ps even on a 64 core machine.</p>')}
''', kw=['scheduler', 'GMP', 'GOMAXPROCS', 'work stealing', 'run queue', 'preemption', 'NumGoroutine', 'containers'])

K.lesson('versus', 'Concurrency is not parallelism', f'''
{talk('Concurrency means dealing with many things at once, like one cook handling three dishes by switching between them. Parallelism means doing many things at the very same moment, like three cooks each making one dish. Go lets you write concurrent programs, and if the machine has several cores, the scheduler runs them in parallel for free. Set GOMAXPROCS to 1 in the animation: the program is still concurrent and still correct, it just is not parallel.')}
{versus('Goroutines against operating system threads', ['Feature', 'Goroutine', 'OS thread'], [
    ['Starting stack', 'About 2 KB, grows as needed', 'Often 1 to 8 MB, fixed'],
    ['Created by', 'The Go runtime, very fast', 'The operating system, slower'],
    ['Switching', 'In user space, nanoseconds', 'Kernel context switch, microseconds'],
    ['Practical count', 'Hundreds of thousands', 'Thousands'],
    ['Identity', 'No ID you can read, on purpose', 'Thread ID']], 'Goroutines are cheap enough to use one per task, which keeps code simple.')}
{note('Goroutines that wait forever never get cleaned up. This is a goroutine leak. Every goroutine you start should have a clear way to finish.', 'warn')}
''', kw=['concurrency', 'parallelism', 'Rob Pike', 'goroutine versus thread', 'goroutine leak'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Start goroutines with go and wait for them with a WaitGroup.</p>',
        '<p>Pass data as parameters, avoid sharing writes, use wg.Go, know that main does not wait.</p>',
        '<p>The G, M, P scheduler, GOMAXPROCS, preemption, leaks, and when more goroutines stop helping.</p>',
        '<p>Reading scheduler traces (GODEBUG=schedtrace, go tool trace), blocking system calls and handoff, and tuning for containers.</p>')}
{grow('Start goroutines.', 'Coordinate them.', 'Understand the scheduler.')}
{task('squares', 'e', 'Squares in parallel', '<p>Use goroutines and a WaitGroup to fill <code>out[i] = i * i</code> for i from 0 to 4, then print <code>[0 1 4 9 16]</code>.</p>', """
package main

import (
	"fmt"
	"sync"
)

func main() {
	var wg sync.WaitGroup
	out := make([]int, 5)
	_ = &wg
	fmt.Println(out)
}
""", """
package main

import (
	"fmt"
	"sync"
)

func square(i int, out []int, wg *sync.WaitGroup) {
	defer wg.Done()
	out[i] = i * i
}

func main() {
	var wg sync.WaitGroup
	out := make([]int, 5)
	for i := range 5 {
		wg.Add(1)
		go square(i, out, &wg)
	}
	wg.Wait()
	fmt.Println(out)
}
""", '[0 1 4 9 16]\n', 'Add before go, Done in the goroutine, Wait before printing.')}
''', kw=['beginner', 'expert', 'parallel squares'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>go f()</b> runs f in a new goroutine. Goroutines are tiny (about 2 KB to start).',
    '<b>main does not wait</b>. Use sync.WaitGroup: Add, Done, Wait, or wg.Go since Go 1.25.',
    '<b>Scheduler</b>: Gs run on Ms through GOMAXPROCS Ps, with local queues, work stealing and preemption.',
    '<b>Concurrency</b> is structure, parallelism is running at the same time. Go gives you both.',
    '<b>Every goroutine needs an exit</b>, or it leaks.'],
    'Concurrency 1.2: channels.')}
''', kw=['summary'])

K.quiz('e', 'How do you start a goroutine?', ['thread f()', 'go f()', 'async f()', 'spawn f()'], 1, 'Two letters.', 'The go statement.')
K.quiz('e', 'What happens to running goroutines when main returns?', ['main waits', 'The program ends and they stop', 'They keep running', 'They restart'], 1, 'No waiting.', 'Use a WaitGroup.')
K.quiz('e', 'About how big is a new goroutine stack?', ['2 KB', '1 MB', '8 MB', '64 bytes'], 0, 'Tiny.', 'It starts small and grows.')
K.quiz('e', 'Which call blocks until a WaitGroup reaches zero?', ['Done', 'Wait', 'Add', 'Go'], 1, 'Wait.', 'Wait blocks.')
K.quiz('m', 'Where should wg.Add(1) go?', ['Inside the goroutine', 'Before the go statement', 'After Wait', 'Anywhere'], 1, 'Before go.', 'Otherwise Wait might run before Add.')
K.quiz('m', 'What does wg.Go(f) do (Go 1.25)?', ['Runs f now', 'Adds 1, runs f in a goroutine, calls Done when f returns', 'Waits', 'Panics'], 1, 'Shortcut.', 'It replaces Add, go and Done.')
K.quiz('m', 'What is GOMAXPROCS by default?', ['1', 'The number of CPU cores (or the container CPU limit)', '256', 'Unlimited'], 1, 'One P per core.', 'Go 1.25 also respects container limits.')
K.quiz('m', 'What does a P do when its queue is empty?', ['Sleeps forever', 'Steals goroutines from another P', 'Exits', 'Spins one goroutine'], 1, 'Work stealing.', 'It takes half of a busy queue.')
K.quiz('h', 'Why pass a *sync.WaitGroup and not a WaitGroup?', ['Style', 'A copy has its own counter, so Done would not reach the original', 'Speed', 'Required by vet only'], 1, 'Copies.', 'go vet warns about copying locks.')
K.quiz('h', 'Since which Go version can the runtime preempt a goroutine in a tight loop?', ['Go 1.0', 'Go 1.14', 'Go 1.21', 'Go 1.5'], 1, 'Async preemption.', 'Go 1.14 added signal based preemption.')
K.quiz('x', 'Interview: concurrency against parallelism?', ['Same', 'Concurrency is structuring independent tasks, parallelism is running them at the same instant', 'Parallelism is slower', 'Concurrency needs many cores'], 1, 'Rob Pike.', 'Concurrency is about dealing with lots of things, parallelism about doing lots of things.')

K.calc('e', 'Three dishes take 30, 20 and 10 ms. Cooked at the same time, about how long in total?', '30', 'The longest one.', ['They overlap.', 'The slowest is 30 ms.', eq('about 30 ms')], check=30)
K.calc('e', 'Same dishes one after another?', '60', 'Add them.', ['30 + 20 + 10.', 'No overlap.', eq('60 ms')], check=60)
K.calc('m', '100000 goroutines at 2 KB each. About how many MB of stack?', '200', 'Multiply.', ['100000 &times; 2 KB = 200000 KB.', '/ 1000.', eq('about 200 MB')], check=200, tol=5)
K.calc('m', 'Work of 12 units split evenly over 4 Ps. Time if perfectly parallel?', '3', 'Divide.', ['12 / 4.', 'No overhead.', eq('3 units')], check=3)
K.calc('h', 'A P with 8 goroutines is robbed by an idle P. How many move?', '4', 'Half.', ['Stealing takes half.', '8 / 2.', eq('4')], check=4)
K.calc('h', 'A tight loop holds a P. After about how many ms can Go preempt it?', '10', 'Async preemption.', ['sysmon checks running goroutines.', 'Time slice about 10 ms.', eq('about 10 ms')], check=10)

K.must('go', 'go f(x) starts a goroutine. Arguments are evaluated now. main does not wait.')
K.must('WaitGroup', 'Add before go, defer Done inside, Wait to block. wg.Go(f) since Go 1.25. Pass by pointer.')
K.must('Scheduler', 'G, M, P. GOMAXPROCS Ps (cores or container limit). Local queues, work stealing, preemption after about 10 ms.')
K.must('Cost', 'About 2 KB stack to start, grows on demand. Hundreds of thousands are fine.')
K.must('Hygiene', 'Every goroutine needs a way to end. Pass values as parameters. Write to separate slots or synchronise.')

T = K.topic(
    slug='go-goroutines', topic='go-goroutines', step=(1, 'Goroutines and channels', 'go-c1', 'Goroutines, channels and select.', 'Intermediate'),
    title='Goroutines', short='Goroutines', badge='1.1', minutes=45,
    lead='Run many things at once with goroutines, wait for them with WaitGroup and wg.Go, and see how the G, M, P scheduler shares a few cores among thousands of goroutines.',
    desc='Go goroutines, go statement, sync.WaitGroup, WaitGroup.Go Go 1.25, scheduler, GMP, GOMAXPROCS, work stealing, preemption, NumGoroutine, concurrency versus parallelism, goroutine versus thread, goroutine leak',
    summary='Goroutines, WaitGroup, wg.Go, the scheduler and concurrency against parallelism.',
    keywords=['goroutine', 'WaitGroup', 'scheduler', 'GOMAXPROCS', 'concurrency'],
    recap='<p>A goroutine is a cheap concurrent function. Start it with go, wait with a WaitGroup, and let the scheduler spread the work over the cores.</p>',
    added='2026-12-03')
