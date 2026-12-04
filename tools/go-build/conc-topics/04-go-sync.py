# Concurrency 2.1: the sync package, atomics and the race detector. Checked against the sync package docs (Mutex,
# RWMutex, Once, OnceFunc, OnceValue and OnceValues added in Go 1.21, Map, Pool, Cond), the sync/atomic docs (typed
# atomics such as atomic.Int64 and atomic.Bool since Go 1.19), the Go memory model, and the Data Race Detector article
# (go run -race, go test -race, the WARNING: DATA RACE report, exit status 66).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, task

chapter('go-sync')
K = Kit()

K.lesson('race', 'The problem: a data race', f'''
{talk('When two goroutines touch the same variable at the same time and at least one of them writes, you have a data race. The result depends on luck. counter plus plus looks like one step, but the computer does three: read the value, add one, write it back. If two goroutines both read 5, both write 6, and one increment is lost. It is like two bank clerks updating the same passbook from memory. Watch it happen in the animation.')}
{viz('gorace')}
{gomodule('racy', {
    'go.mod': """
module example.com/racy

go 1.27
""",
    'main.go': """
package main

import (
	"fmt"
	"sync"
)

func main() {
	counter := 0
	var wg sync.WaitGroup
	for range 2 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for range 1000 {
				counter++
			}
		}()
	}
	wg.Wait()
	fmt.Println("counter:", counter)
}
"""}, cmd=(('go', 'vet', '.'), ('go', 'run', '-race', '.')), notes={'main.go': {16: 'Both goroutines read and write counter with no synchronisation.'}},
    title='Catching the race with go run -race', want_error=True)}
{note('The race detector finds races that actually happen while the program runs, so run your tests with go test -race. It makes programs slower and bigger, so it is for testing, not production builds.', 'tip')}
''', kw=['data race', 'race condition', 'race detector', '-race', 'lost update', 'counter++'])

K.lesson('mutex', 'Mutex and RWMutex', f'''
{talk('A mutex, short for mutual exclusion, is a lock that only one goroutine can hold at a time. It is like the single key to a shop changing room. Lock takes the key, waiting if someone else has it, and Unlock gives it back. Put defer Unlock right after Lock so you can never forget. When many goroutines read and only a few write, an RWMutex lets all the readers in together, and a writer gets the room alone.')}
{gorun('mutex', """
package main

import (
	"fmt"
	"sync"
)

type Counter struct {
	mu sync.Mutex
	n  map[string]int
}

func (c *Counter) Inc(key string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.n[key]++
}

func (c *Counter) Get(key string) int {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.n[key]
}

func visit(c *Counter, page string, wg *sync.WaitGroup) {
	defer wg.Done()
	c.Inc(page)
}

func main() {
	c := &Counter{n: map[string]int{}}
	var wg sync.WaitGroup
	for i := range 30 {
		wg.Add(1)
		page := "home"
		if i%3 == 0 {
			page = "about"
		}
		go visit(c, page, &wg)
	}
	wg.Wait()
	fmt.Println(c.Get("home"), c.Get("about"))
}
""", {9: 'Keep the mutex next to the data it protects.',
      14: 'Only one goroutine at a time gets past Lock.',
      15: 'defer Unlock right away, so every return path unlocks.',
      16: 'Maps are not safe for concurrent writes, so the lock is required.',
      41: 'Always 20 and 10, however the goroutines interleave.'})}
{table(['Type', 'Use when'], [
    ['<code>sync.Mutex</code>', 'One goroutine at a time may touch the data'],
    ['<code>sync.RWMutex</code>', 'Many readers, few writers: RLock and RUnlock for reads'],
    ['<code>atomic.Int64</code>, <code>atomic.Bool</code>, <code>atomic.Pointer[T]</code>', 'A single number, flag or pointer'],
    ['<code>sync.Once</code>, <code>sync.OnceValue</code>', 'Run set up code exactly once'],
    ['<code>sync.Map</code>', 'Keys written once and read many times, or disjoint keys per goroutine'],
    ['<code>sync.Pool</code>', 'Reuse temporary objects such as buffers to reduce garbage']])}
{note('Never copy a struct that contains a Mutex after first use. Use pointer receivers. go vet reports copied locks.', 'warn')}
''', kw=['sync.Mutex', 'Lock', 'Unlock', 'defer Unlock', 'RWMutex', 'RLock', 'critical section', 'copylocks'])

K.lesson('atomic', 'Atomics and Once', f'''
{talk('For a single counter or flag, a whole lock is more than you need. The sync atomic package does the read, change and write as one step the hardware cannot split. Since Go 1.19 there are friendly typed versions like atomic dot Int64 with Add and Load. For set up that must happen exactly once, such as loading a config file the first time someone needs it, use sync dot Once, or since Go 1.21 sync dot OnceValue, which also remembers the result.')}
{gorun('atomic', """
package main

import (
	"fmt"
	"sync"
	"sync/atomic"
)

var hits atomic.Int64

var loadConfig = sync.OnceValue(func() string {
	fmt.Println("loading config once")
	return "port=8080"
})

func handle(wg *sync.WaitGroup) {
	defer wg.Done()
	hits.Add(1)
	_ = loadConfig()
}

func main() {
	var wg sync.WaitGroup
	for range 50 {
		wg.Add(1)
		go handle(&wg)
	}
	wg.Wait()
	fmt.Println("hits:", hits.Load(), "config:", loadConfig())
}
""", {9: 'A typed atomic. Its zero value is ready to use.',
      11: 'Go 1.21: OnceValue runs the function the first time and caches its result.',
      18: 'Add is one indivisible step.',
      19: 'Fifty goroutines call it, but the message prints only once.',
      28: 'Load reads safely: always 50.'})}
''', kw=['sync/atomic', 'atomic.Int64', 'atomic.Bool', 'CompareAndSwap', 'sync.Once', 'OnceValue', 'Go 1.21'])

K.lesson('choose', 'Channels or locks', f'''
{talk('Go gives you both channels and locks, and each fits a different job. Channels are best when you hand work or results from one goroutine to another, like passing parcels along. A mutex is best when several goroutines share a piece of state, like a cache or a counter, and just need to take turns. A rule of thumb from the Go wiki: use whichever makes the code simplest and clearest.')}
{versus('Channels against mutexes', ['Situation', 'Channel', 'Mutex'], [
    ['Passing ownership of data', 'Yes', 'No'],
    ['Distributing work, pipelines', 'Yes', 'No'],
    ['Signalling done or cancel', 'Yes, close(done) or context', 'No'],
    ['Guarding a cache, map or struct', 'Possible but clumsy', 'Yes'],
    ['A single counter', 'Overkill', 'Or better, an atomic']], 'Pass data with channels, guard state with mutexes.')}
{deep('sync.Cond and when you need it', '<p>sync.Cond lets goroutines wait for a condition, such as a queue becoming non empty, and be woken with Signal or Broadcast. It is rarely needed in Go because channels cover most cases, but it appears in some lower level libraries.</p>')}
''', kw=['channel versus mutex', 'shared state', 'ownership', 'sync.Cond'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Protect shared data with a Mutex and defer Unlock.</p>',
        '<p>RWMutex, atomics, Once and OnceValue, sync.Map, go test -race in every project.</p>',
        '<p>Lock ordering to avoid deadlocks, keeping critical sections short, choosing channels or locks.</p>',
        '<p>Mutex starvation mode, false sharing on cache lines, lock free structures with CompareAndSwap, and sync.Pool tuning.</p>')}
{grow('Lock shared data.', 'Pick the right tool.', 'Make it fast and correct.')}
{task('safe', 'm', 'A safe counter', '<p>Ten goroutines each add 100 to <code>total</code>. Protect it with a <code>sync.Mutex</code> so the program always prints <code>1000</code>.</p>', """
package main

import (
	"fmt"
	"sync"
)

var total int

func add(wg *sync.WaitGroup) {
	defer wg.Done()
	for range 100 {
		total++
	}
}

func main() {
	var wg sync.WaitGroup
	for range 10 {
		wg.Add(1)
		go add(&wg)
	}
	wg.Wait()
	fmt.Println("total is racy, fix it")
}
""", """
package main

import (
	"fmt"
	"sync"
)

var (
	mu    sync.Mutex
	total int
)

func add(wg *sync.WaitGroup) {
	defer wg.Done()
	for range 100 {
		mu.Lock()
		total++
		mu.Unlock()
	}
}

func main() {
	var wg sync.WaitGroup
	for range 10 {
		wg.Add(1)
		go add(&wg)
	}
	wg.Wait()
	fmt.Println(total)
}
""", '1000\n', 'A package level mu next to total, Lock and Unlock around total++.')}
''', kw=['beginner', 'expert', 'safe counter'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Data race</b>: two goroutines, same memory, at least one write, no sync. Results become random.',
    '<b>-race</b>: go run -race and go test -race find races that happen and exit with status 66.',
    '<b>Mutex</b>: Lock, defer Unlock. RWMutex for many readers. Never copy a lock.',
    '<b>Atomics and Once</b>: atomic.Int64 for counters, OnceValue (Go 1.21) for one time set up.',
    '<b>Choose</b>: channels to pass data, mutexes to guard state.'],
    'Concurrency 2.2: context.')}
''', kw=['summary'])

K.quiz('e', 'What is a data race?', ['A fast program', 'Two goroutines access the same memory at once, at least one writing, without sync', 'A slow channel', 'A compile error'], 1, 'Unsynchronised access.', 'The result depends on timing.')
K.quiz('e', 'Which flag turns on the race detector?', ['-v', '-race', '-x', '-debug'], 1, 'race.', 'go run -race, go test -race.')
K.quiz('e', 'What should follow mu.Lock() almost always?', ['mu.Lock()', 'defer mu.Unlock()', 'return', 'go'], 1, 'Never forget.', 'defer unlocks on every path.')
K.quiz('e', 'Is a Go map safe for writes from many goroutines?', ['Yes', 'No, guard it with a mutex', 'Only small maps', 'Only with make'], 1, 'Not safe.', 'Concurrent writes crash.')
K.quiz('m', 'Why can counter++ from two goroutines lose updates?', ['Overflow', 'It is a read, an add and a write that can interleave', 'Compiler bug', 'GC'], 1, 'Three steps.', 'Both may read the same old value.')
K.quiz('m', 'When is RWMutex better than Mutex?', ['Always', 'Many readers and few writers', 'Few readers', 'Never'], 1, 'Shared reads.', 'Readers can hold RLock together.')
K.quiz('m', 'What does sync.OnceValue(f) return?', ['f', 'A function that runs f once and returns the cached result', 'A channel', 'A mutex'], 1, 'Go 1.21.', 'Later calls return the same value.')
K.quiz('m', 'Which is best for one shared counter?', ['A channel', 'atomic.Int64', 'A goroutine', 'A map'], 1, 'Lightest tool.', 'Atomic add is one hardware step.')
K.quiz('h', 'What exit status does a program stopped by the race detector use by default?', ['1', '66', '2', '0'], 1, 'Special code.', 'Races found give exit status 66.')
K.quiz('h', 'What does go vet copylocks catch?', ['Unused locks', 'A struct with a Mutex being copied by value', 'Deadlocks', 'Slow locks'], 1, 'Copies.', 'A copied lock is a separate lock.')
K.quiz('x', 'Interview: two goroutines lock A then B, and B then A. What can happen?', ['Nothing', 'Deadlock, each waiting for the other', 'A race', 'Faster code'], 1, 'Lock ordering.', 'Always take locks in the same order.')

K.calc('e', '30 visits, every third (i % 3 == 0) is about. How many about visits?', '10', 'i = 0, 3, ... 27.', ['Multiples of 3 below 30.', '0 to 27 is 10 numbers.', eq('10')], check=10)
K.calc('e', 'And home visits?', '20', 'The rest.', ['30 - 10.', 'Locked map counts all.', eq('20')], check=20)
K.calc('m', '2 goroutines each do counter++ 1000 times. What is the right answer?', '2000', 'Add.', ['1000 + 1000.', 'With proper sync.', eq('2000')], check=2000)
K.calc('m', 'In the animation with 2 increments each and no lock, how many updates are lost?', '2', 'Each round loses one.', ['Round 1: both read 0, both write 1.', 'Round 2: both read 1, both write 2.', eq('4 - 2 = 2 lost')], check=2)
K.calc('h', '50 goroutines call hits.Add(1). What does hits.Load() return after Wait?', '50', 'Atomics never lose.', ['Each Add is indivisible.', '50 calls.', eq('50')], check=50)
K.calc('h', 'A critical section takes 2 ms and 100 goroutines need it once each. Minimum total time?', '200', 'One at a time.', ['Only one holder at a time.', '100 &times; 2 ms.', eq('200 ms')], check=200)

K.must('Races', 'Same memory, two goroutines, one write, no sync. Find them with go test -race.')
K.must('Mutex', 'mu.Lock(), defer mu.Unlock(). Keep the lock next to the data. Do not copy it.')
K.must('RWMutex', 'RLock for readers, Lock for writers.')
K.must('Atomics and Once', 'atomic.Int64, atomic.Bool, atomic.Pointer. sync.Once, OnceFunc, OnceValue (Go 1.21).')
K.must('Choosing', 'Channels move data, mutexes guard state. Same lock order everywhere to avoid deadlock.')

T = K.topic(
    slug='go-sync', topic='go-sync', step=(2, 'Safe sharing and cancellation', 'go-c2', 'Locks, atomics, the race detector and context.', 'Advanced'),
    title='Mutexes, atomics and the race detector', short='sync and races', badge='2.1', minutes=50,
    lead='Share data safely between goroutines: see a data race, catch it with go run -race, fix it with Mutex, RWMutex and atomics, and run set up once with OnceValue.',
    desc='Go data race, race detector, go run -race, sync.Mutex, RWMutex, defer Unlock, sync/atomic, atomic.Int64, sync.Once, OnceValue Go 1.21, sync.Map, sync.Pool, channels versus mutexes, deadlock lock ordering',
    summary='Data races, the race detector, Mutex, RWMutex, atomics and Once.',
    keywords=['mutex', 'race', 'atomic', 'Once', 'sync'],
    recap='<p>When goroutines share data, make the access safe with a mutex or an atomic, and let go test -race check your work.</p>',
    added='2026-12-03')
