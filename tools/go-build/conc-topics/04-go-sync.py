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
<h3>Two people and one shopping list</h3>
<p>On the fridge there is a note, &ldquo;Eggs: 5&rdquo;. Anna sees it, thinks &ldquo;plus one&rdquo;, and goes to look for a pencil. Meanwhile Karim comes past, sees &ldquo;Eggs: 5&rdquo;, also thinks &ldquo;plus one&rdquo;, and has a pencil in his pocket. He writes 6. Then Anna comes back and writes 6. Two people have counted up, and it says 6 and not 7.</p>
<p>Neither did anything wrong. Each one read, calculated and wrote. The trouble is that in between somebody else was there.</p>
{viz('gorace')}
<h3>Three steps that look like one</h3>
<p><code>counter++</code> looks like a single action. For the computer there are three. Fetch the number from the memory, add one, bring it back.</p>
<p>In the animation A and B each do this twice. Four times plus one, so 4 should come out. A reads 0, B reads 0. A has 1, B has 1. A writes 1, B writes 1. Then once more the same thing with 1. At the end it says 2. Half of it has vanished.</p>
<p>Tick the box with the lock. Now A does all three steps, and only then does B get their turn. 4. It takes a bit longer, since one always has to wait. But it is right.</p>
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
<h3>The nasty thing about it</h3>
<p>Look at the output. <code>counter: 2000</code>. Two goroutines, 1,000 each, precisely right! And below it: &ldquo;WARNING: DATA RACE&rdquo;.</p>
<p>This time it went well. Perhaps it goes well a thousand times. On your computer, in the test, in front of the boss. Then it is running on a server with 64 cores under load, and one night 1,997 comes out. Nobody finds it, because as soon as somebody looks, it is right again. A race is not a mistake that happens. It is a mistake that can happen.</p>
<p>This is why there is the detector. <code>go run -race</code> or <code>go test -race</code>. It watches who touches which place in the memory, and it raises the alarm if two do so without an agreement, even if the result happened to be right. It says where the reading was, where the writing was, both in line 16, and who started the two goroutines. Your program becomes five to ten times slower with it. So use it in tests and not in real operation. But in tests use it always.</p>
{note('The race detector finds races that actually happen while the program runs, so run your tests with go test -race. It makes programs slower and bigger, so it is for testing, not production builds.', 'tip')}
<h3>Why even simple reading is dangerous</h3>
<p>One could think, &ldquo;I am only reading, and at worst I get the old number.&rdquo; For a whole number this often happens to be true. For a text it is not. A text consists of an address and a length, two parts. If somebody is just replacing &ldquo;Yes&rdquo; by &ldquo;Certainly&rdquo;, then you may catch the address of the old one and the length of the new one. You then read 9 characters from a place at which there are only 3. What comes behind it is anybody&rsquo;s guess.</p>
<p>The same goes for slices and interfaces. So the rule is quite simple and has no exceptions. If at least one writes, then all of them need an agreement, the readers too. If nobody writes any longer, then a thousand may read at the same time without anything. This is why one likes to prepare data completely, then share it, and never change it again after that.</p>
''', kw=['data race', 'race condition', 'race detector', '-race', 'lost update', 'counter++'])

K.lesson('mutex', 'Mutex and RWMutex', f'''
<h3>The key to the changing room</h3>
<p>In a small shop there is one changing room and one key, which hangs on a hook. Whoever wants to go in takes it. If the hook is empty, one waits. Whoever comes out hangs it up again.</p>
<p>In Go this key is called <code>Mutex</code>. <code>Lock()</code> takes it, and if it is gone, waits. <code>Unlock()</code> hangs it up again.</p>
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
<h3>Thirty visitors</h3>
<p>30 goroutines count visits to pages. Every third goes to &ldquo;about&rdquo;, the others to &ldquo;home&rdquo;. A map is counted in, and you know that Go stops the whole program if two write into a map at the same time. The lock makes sure that only ever one of them is at it. 20 and 10. Always.</p>
<p>Look at the struct. The <code>mu</code> stands directly above the field that it protects. This is a custom, and a good one. Whoever sees <code>n</code> sees the lock on top of it at once. From outside one cannot get at either of them, both are written in small letters. The only way leads through <code>Inc</code> and <code>Get</code>, and both take the key. So nobody can forget it.</p>
<p>Even <code>Get</code>, which only reads, takes the key. &ldquo;Reading does no harm,&rdquo; many people think. But if somebody is writing at the same moment, then you may be reading something half finished.</p>
<h3>defer, straight away</h3>
<p><code>c.mu.Lock()</code> and directly underneath <code>defer c.mu.Unlock()</code>. If you only write the Unlock at the end, then one day somebody will build in a <code>return</code> in the middle. The key is gone, the door is locked, and from then on everybody waits in front of it for ever. With defer it cannot happen.</p>
{table(['Type', 'Use when'], [
    ['<code>sync.Mutex</code>', 'One goroutine at a time may touch the data'],
    ['<code>sync.RWMutex</code>', 'Many readers, few writers: RLock and RUnlock for reads'],
    ['<code>atomic.Int64</code>, <code>atomic.Bool</code>, <code>atomic.Pointer[T]</code>', 'A single number, flag or pointer'],
    ['<code>sync.Once</code>, <code>sync.OnceValue</code>', 'Run set up code exactly once'],
    ['<code>sync.Map</code>', 'Keys written once and read many times, or disjoint keys per goroutine'],
    ['<code>sync.Pool</code>', 'Reuse temporary objects such as buffers to reduce garbage']])}
<h3>Many readers, one writer</h3>
<p>In a museum fifty people may look at a painting at the same time. But if it is being restored, everybody has to go out. For this there is <code>RWMutex</code>. <code>RLock</code> for looking, many at the same time. <code>Lock</code> for changing, all alone.</p>
<p>It sounds as if one should always take it. But it is more complicated inside and thus slower. If the looking only takes a few billionths of a second, a normal Mutex wins. It is worth it if there is a great deal of reading, if it takes a while, and if there is little writing.</p>
<h3>Do not take it to lunch</h3>
<p>Hold the key only for as long as necessary. If somebody in the changing room begins to telephone, the queue gets longer. In a program this means: never do anything over the network while you are holding a lock. Fetch first, then take the lock, enter it, and give it back.</p>
{note('Never copy a struct that contains a Mutex after first use. Use pointer receivers. go vet reports copied locks.', 'warn')}
<h3>Checking the numbers</h3>
<p>30 calls, i from 0 to 29. Divisible by 3 are 0, 3, 6 and so on up to 27, these are 10. They go to &ldquo;about&rdquo;. The other 20 go to &ldquo;home&rdquo;. <code>20 10</code> is in the output. It does not matter in which order they come in. The first one may be number 17. It takes the key, looks in the map, finds nothing, so 0, writes a 1, and returns the key.</p>
<p>Without the lock one of three things would happen. The right numbers by luck. Numbers that are too small. Or the abrupt end with &ldquo;concurrent map writes&rdquo;. You never know which. A program that does one of three things is not a program, it is a lottery.</p>
''', kw=['sync.Mutex', 'Lock', 'Unlock', 'defer Unlock', 'RWMutex', 'RLock', 'critical section', 'copylocks'])

K.lesson('atomic', 'Atomics and Once', f'''
<h3>The turnstile</h3>
<p>At the entrance to the swimming pool there is a turnstile that counts. Nobody has to take a key for this. One pushes through, it clicks, the number is one higher. Two people cannot push at the same time, it is built like this.</p>
<p>For a single number a processor has such a turnstile. Read, add, write, in a single step that cannot be interrupted. In Go it is in <code>sync/atomic</code>.</p>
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
<h3>Fifty requests</h3>
<p>50 goroutines each call <code>hits.Add(1)</code>. At the end it says 50. No lock, no queue. It takes a few billionths of a second.</p>
<p>But it only works for one number at a time. If you have two that belong together, the number of orders and the total amount, then between the two clicks somebody could look and see an order without an amount. As soon as two things have to fit together, take the lock.</p>
<h3>Something that is only to be done once</h3>
<p>In a holiday flat there is an instruction, &ldquo;Whoever comes first turns on the heating.&rdquo; Not everybody, and not nobody. The first one does it, and all who come while it is starting up wait a moment.</p>
<p><code>sync.OnceValue</code> does this. In the output &ldquo;loading config once&rdquo; appears a single time, although 50 of them have asked. The first one loads, the others wait and get the same result. Without this one would build it with an <code>if config == nil</code>, and then precisely the race from above would be back. Two see at the same time that nothing is there, and both load.</p>
<h3>Comparing and swapping</h3>
<p>There is one more operation with a strange name, <code>CompareAndSwap(old, new)</code>. It says, &ldquo;If there is still a 5 in it, then make it a 6. Otherwise leave it and tell me.&rdquo; With it one can build something that a simple Add cannot do, for instance remembering the highest value.</p>
<p>One reads the highest value so far, 5. One has a 6. &ldquo;If it still says 5, write 6.&rdquo; Answer yes: finished. Answer no: in the meantime somebody else was there. So read again, perhaps it is now 8, and then there is nothing more to do. You will see this in the program with the semaphore, two chapters further on.</p>
<p>It is like at an auction. &ldquo;I bid 60, if 50 is still the highest.&rdquo; If somebody has already said 80, then your sixty is off the table, and you decide anew.</p>
''', kw=['sync/atomic', 'atomic.Int64', 'atomic.Bool', 'CompareAndSwap', 'sync.Once', 'OnceValue', 'Go 1.21'])

K.lesson('choose', 'Channels or locks', f'''
<h3>Handing over or taking turns</h3>
<p>There are two kinds of working together. In a relay race there is a baton, and it goes from one to the next. Whoever has it runs. In a shared kitchen there is a fridge that belongs to everybody, and one takes turns.</p>
<p>Channels are for the relay race, locks for the fridge.</p>
{versus('Channels against mutexes', ['Situation', 'Channel', 'Mutex'], [
    ['Passing ownership of data', 'Yes', 'No'],
    ['Distributing work, pipelines', 'Yes', 'No'],
    ['Signalling done or cancel', 'Yes, close(done) or context', 'No'],
    ['Guarding a cache, map or struct', 'Possible but clumsy', 'Yes'],
    ['A single counter', 'Overkill', 'Or better, an atomic']], 'Pass data with channels, guard state with mutexes.')}
<h3>A question that helps</h3>
<p>Ask: after I have handed this over, do I still need it? If not, if it now belongs to the next one, then a channel. If everybody goes on using it, if they only want to look something up quickly or change a number, then a lock.</p>
<p>Many who are new to Go have heard that channels are the right way, and build a goroutine that does nothing but guard a map and that one asks through two channels. It works. It is 40 lines instead of 8, and slower. The Go team itself writes on its pages: do not be afraid of the Mutex if it fits better.</p>
{deep('sync.Cond and when you need it', '<p>sync.Cond lets goroutines wait for a condition, such as a queue becoming non empty, and be woken with Signal or Broadcast. It is rarely needed in Go because channels cover most cases, but it appears in some lower level libraries.</p>')}
<h3>Two keys</h3>
<p>As long as there is one lock, not much can go wrong. With two it gets dangerous. Anna has the key to the cellar and needs the one for the attic. Karim has the one for the attic and needs the one for the cellar. Both wait for each other, for ever. This is the deadlock from the last chapter but one, only with locks.</p>
<p>The remedy is an agreement: always in the same order. First cellar, then attic, for everybody. Then it cannot happen. If you catch yourself needing three locks, then draw a picture first.</p>
<h3>Three decisions with a reason</h3>
<p>A cache with exchange rates. 500 goroutines look something up, once a minute somebody enters new ones. A lock, perhaps an RWMutex. Nobody hands anything over to anybody.</p>
<p>An upload in which 20 files are to be processed by 4 workers. A channel. Each file belongs to precisely one worker, and nobody else is to touch it afterwards.</p>
<p>Telling all of them to stop. Closing a channel or a context, since this is a message to everybody at the same time. With a lock and a variable <code>stopped</code>, each one would have to keep on looking, and whoever is just waiting for something would not notice it.</p>
<p>If you are still unsure, then write both versions, ten lines each, and show them to somebody. Take the one for which you need less explaining.</p>
''', kw=['channel versus mutex', 'shared state', 'ownership', 'sync.Cond'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Protect shared data with a Mutex and defer Unlock.</p>',
        '<p>RWMutex, atomics, Once and OnceValue, sync.Map, go test -race in every project.</p>',
        '<p>Lock ordering to avoid deadlocks, keeping critical sections short, choosing channels or locks.</p>',
        '<p>Mutex starvation mode, false sharing on cache lines, lock free structures with CompareAndSwap, and sync.Pool tuning.</p>')}
{grow('Lock shared data.', 'Pick the right tool.', 'Make it fast and correct.')}
<h3>Calculating how long the queue gets</h3>
<p>A lock is held for 1 microsecond. Then at most a million can pass through per second, no matter how many cores there are. That sounds like a lot, and for nearly everything it is. Now somebody puts a database query of 5 milliseconds inside. Now it is 200 per second. The server has 64 cores and is standing around at 200.</p>
<p>This is the calculation that you should do for every lock: one second divided by the time for which it is held. If the result is close to what your server is supposed to manage, then there will be a queue. Making the time shorter helps more than anything else. If this is not enough, then several locks are taken, for instance 16 maps with 16 locks, and the key decides which one.</p>
<h3>A second example: the registry office in Porto Novo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the registry office in Porto Novo there is a big book in which births are entered. Each one gets a consecutive number. There are two clerks, Mr Dossou and Mrs Adjovi.</p>
<p>One Monday Mr Dossou looks into the book. The last number is 411. He goes to his desk, fills in the certificate for a girl, 412, and stamps it. Mrs Adjovi has looked into the book three minutes later. There too it still said 411. She stamps a certificate for a boy, 412. In the evening there are two children with the same number. The day before it had gone well, and the day before that too. &ldquo;We have been doing it like this for nine years,&rdquo; says Mr Dossou. &ldquo;Then it has been going wrong for nine years,&rdquo; says Mrs Adjovi, &ldquo;and we have not noticed.&rdquo;</p>
<p>They put a wooden seal beside the book. Whoever holds the seal may look into it and write in it. Without the seal one does not even look. Mr Dossou finds this exaggerated. &ldquo;I only wanted to see something!&rdquo; But on Thursday he had looked while Mrs Adjovi was in the middle of writing, and had read 41, because the 9 was not there yet.</p>
<p>In the second week he goes to lunch with the seal in his jacket pocket. There are 20 people in the corridor. Nobody can do anything. After this there is a string on the seal, and it is just long enough to reach from the book to the chair. If you stand up, it pulls you back.</p>
<p>Then it turns out that he fetches the parents&rsquo; papers while he is holding the seal. This means going down to the archive, seven minutes. Entering the number takes ten seconds. &ldquo;Fetch the papers first,&rdquo; says Mrs Adjovi, &ldquo;and only then take the seal.&rdquo; In the afternoon there is no longer a queue.</p>
<p>At the entrance there is a small counter that clicks with each visitor. Nobody needs the seal for this. The head of the office wants to know how many came and how many births were entered, and he wants both at the same time. &ldquo;Then the counter is not enough for it,&rdquo; says Mrs Adjovi. &ldquo;Between the one and the other somebody can always come in through the door.&rdquo;</p>
<p>In the morning the first one makes coffee. On one morning both come at the same time, both look, both see that there is none. There are two pots. &ldquo;Whoever puts their hand on the tin first,&rdquo; they decide, &ldquo;makes it. The other one sits down.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;I have tested it a hundred times, and it was always right.&rdquo; With a race this says nothing. In the program above it was right as well, 2,000 of 2,000, and the detector still raised the alarm. Do not believe the result, believe the detector. And if it reports something, there is no such thing as a harmless race. The compiler is allowed to assume that there are none, and it then does things that nobody expects.</p>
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
<p>Take a piece of paper with a number, and two people. Each one is to read, go to the other end of the room, add one, come back and write. Do it at the same time, five times each. How much is missing? Then with an object that one has to hold in one&rsquo;s hand while doing it.</p>
<p>And say for each what you would take: a counter for visitors. A map with prices that everybody reads. Orders that go from one to the next. A configuration that is loaded once. Atomic, a lock, a channel, OnceValue.</p>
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
