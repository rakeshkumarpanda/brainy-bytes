# Concurrency 3.2: the memory model, leaks and testing concurrent code. Checked against "The Go Memory Model" (version
# of June 6, 2022: happens before, synchronized before for channels, mutexes, sync.Once and atomics, data race free
# programs behave sequentially consistently), the Data Race Detector article, the testing/synctest package docs
# (generally available in Go 1.25: synctest.Test and synctest.Wait with a fake clock) and the Go 1.27 release notes
# (the goroutineleak profile in runtime/pprof is generally available).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gofile, sh, task

chapter('go-memmodel')
K = Kit()

K.lesson('hb', 'Happens before', f'''
{talk('Inside one goroutine, things happen in the order you wrote them. Between goroutines there is no such promise, unless you connect them with a synchronising event. The Go memory model calls this happens before. A send on a channel happens before the matching receive finishes. An Unlock happens before the next Lock. If a write happens before a read, the read is guaranteed to see it. Without such a link, the compiler and the CPU are free to reorder and cache, and the other goroutine might see old data. Try the four options in the animation.')}
{viz('gohb')}
{table(['Event in goroutine A', 'is synchronized before', 'event in goroutine B'], [
    ['<code>ch &lt;- v</code>', '', 'the matching <code>&lt;-ch</code> completes'],
    ['<code>close(ch)</code>', '', 'a receive that returns because ch is closed'],
    ['<code>mu.Unlock()</code>', '', 'the next <code>mu.Lock()</code> returns'],
    ['<code>once.Do(f)</code> finishing f', '', 'any <code>once.Do</code> returning'],
    ['an atomic write', '', 'an atomic read that sees it'],
    ['<code>go f()</code> statement', '', 'the start of f']])}
{note('The memory model has a simple promise: if your program has no data races, it behaves as if the goroutines took turns, one statement at a time. So the practical rule is not to be clever: synchronise every shared access.', 'tip')}
''', kw=['memory model', 'happens before', 'synchronized before', 'reordering', 'visibility', 'sequential consistency'])

K.lesson('publish', 'Publishing data safely', f'''
{talk('A very common job is for one goroutine to prepare some data and another to use it. The safe ways all create a happens before link: send the data on a channel, close a done channel after writing, guard both with a mutex, or use an atomic for the ready flag. The program below uses close of a channel, which is the simplest. Notice there is no sleep and no polling: the receive simply waits until the data is ready.')}
{gorun('publish', """
package main

import "fmt"

type Config struct {
	Port  int
	Debug bool
}

func load(cfg *Config, ready chan<- struct{}) {
	cfg.Port = 8080
	cfg.Debug = true
	close(ready)
}

func main() {
	var cfg Config
	ready := make(chan struct{})
	go load(&cfg, ready)
	<-ready
	fmt.Println(cfg.Port, cfg.Debug)
}
""", {11: 'Write the data first.',
      13: 'close happens before the receive in main returns.',
      20: 'After this receive main is guaranteed to see both fields.'})}
''', kw=['publish data', 'close channel', 'ready signal', 'safe initialisation'])

K.lesson('leaks', 'Goroutine leaks', f'''
{talk('A goroutine leak is a goroutine that waits forever, usually on a channel that nobody will ever send to or receive from. Each one holds its stack and anything it points to. One leak per request can slowly fill the memory of a server over days. The fix is always to give the goroutine a way out: a buffered channel so its send can finish, a select with ctx dot Done, or closing the channel it waits on.')}
{gorun('leak', """
package main

import (
	"fmt"
	"runtime"
	"time"
)

func fetchLeaky(out chan int) {
	time.Sleep(5 * time.Millisecond)
	out <- 42
}

func fetchSafe(out chan int) {
	time.Sleep(5 * time.Millisecond)
	out <- 42
}

func main() {
	before := runtime.NumGoroutine()
	for range 5 {
		go fetchLeaky(make(chan int))
	}
	for range 5 {
		go fetchSafe(make(chan int, 1))
	}
	time.Sleep(30 * time.Millisecond)
	fmt.Println("goroutines left over:", runtime.NumGoroutine()-before)
}
""", {9: 'Nobody ever reads out, so this send blocks forever.',
      14: 'The same code, but the caller gives a buffer of 1.',
      22: 'Unbuffered and never read: 5 goroutines leak.',
      25: 'Buffered: each send finishes and the goroutine exits.',
      28: '5 leaked goroutines remain.'})}
{sh(['$ go test -race ./...            # find data races while tests run',
     '$ curl localhost:6060/debug/pprof/goroutine?debug=1   # see where goroutines are stuck',
     '$ curl localhost:6060/debug/pprof/goroutineleak       # Go 1.27: goroutines the GC proved can never wake'], title='Finding races and leaks')}
''', kw=['goroutine leak', 'blocked forever', 'NumGoroutine', 'pprof goroutine', 'goroutineleak profile', 'Go 1.27'])

K.lesson('test', 'Testing concurrent code with synctest', f'''
{talk('Tests for code with timeouts used to need real sleeps, which made them slow and flaky. Since Go 1.25 the testing synctest package runs a test inside a bubble with a fake clock. Time only moves forward when every goroutine in the bubble is blocked, so a test of a 5 second timeout finishes instantly and gives the same result every time. synctest dot Wait waits until all goroutines in the bubble are blocked, which is a clean way to say: let everything settle.')}
{gofile('cache_test.go', """
package cache

import (
	"context"
	"testing"
	"testing/synctest"
	"time"
)

func TestTimeout(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		ctx, cancel := context.WithTimeout(t.Context(), 5*time.Second)
		defer cancel()

		time.Sleep(4 * time.Second)
		synctest.Wait()
		if ctx.Err() != nil {
			t.Fatal("expired too early")
		}

		time.Sleep(time.Second)
		synctest.Wait()
		if ctx.Err() != context.DeadlineExceeded {
			t.Fatal("did not expire")
		}
	})
}
""", {11: 'Go 1.25: everything inside runs in a bubble with a fake clock.',
      15: 'This sleep takes no real time. The fake clock jumps 4 seconds.',
      16: 'Wait until every goroutine in the bubble is blocked.',
      21: 'One more second: exactly at the deadline.'}, title='cache_test.go (run with go test)')}
''', kw=['testing/synctest', 'Go 1.25', 'fake clock', 'flaky tests', 'synctest.Wait', 't.Context'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Never share a variable between goroutines without a channel, mutex or atomic.</p>',
        '<p>Run go test -race, publish data with close or channels, give every goroutine an exit.</p>',
        '<p>The happens before rules, finding leaks with pprof and the goroutineleak profile, synctest for timing tests.</p>',
        '<p>How the memory model maps to CPU memory ordering, why benign races do not exist in Go, and how the race detector (ThreadSanitizer) works.</p>')}
{grow('Avoid races.', 'Prove code is safe.', 'Test and debug concurrency.')}
{task('ready', 'm', 'Publish safely', '<p>The program reads <code>msg</code> before it is ready. Use a channel so main waits for <code>prepare</code> and prints <code>hello</code>.</p>', """
package main

import "fmt"

var msg string

func prepare() {
	msg = "hello"
}

func main() {
	go prepare()
	fmt.Println(msg)
}
""", """
package main

import "fmt"

var msg string

func prepare(done chan<- struct{}) {
	msg = "hello"
	close(done)
}

func main() {
	done := make(chan struct{})
	go prepare(done)
	<-done
	fmt.Println(msg)
}
""", 'hello\n', 'Close a done channel after writing, receive from it before reading.')}
''', kw=['beginner', 'expert', 'publish safely'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Happens before</b>: channel sends, closes, Unlock, Once and atomics order events between goroutines.',
    '<b>No races, no surprises</b>: race free programs behave as if goroutines took turns.',
    '<b>Publish</b> data with a channel, close(done), a mutex or an atomic, never a plain flag.',
    '<b>Leaks</b>: every goroutine needs a way out. Find them with pprof and, since Go 1.27, the goroutineleak profile.',
    '<b>Testing</b>: go test -race, and testing/synctest (Go 1.25) for timing without sleeps.'],
    'Standard library: fmt, io and files.')}
''', kw=['summary'])

K.quiz('e', 'What does the race detector need you to do?', ['Nothing', 'Run with -race, usually go test -race', 'Install a plug in', 'Use C'], 1, 'A flag.', 'It is built into the go tool.')
K.quiz('e', 'Is a plain bool flag enough to tell another goroutine that data is ready?', ['Yes', 'No, it is a data race', 'Only on x86', 'Only with GOMAXPROCS=1'], 1, 'No ordering.', 'Use a channel, mutex or atomic.')
K.quiz('e', 'What is a goroutine leak?', ['A memory bug in C', 'A goroutine blocked forever that never exits', 'A fast goroutine', 'A closed channel'], 1, 'Stuck forever.', 'It holds memory until the program ends.')
K.quiz('e', 'A send on a channel happens before what?', ['Nothing', 'The matching receive completes', 'The next send', 'main returns'], 1, 'Channel rule.', 'That is why channels publish data safely.')
K.quiz('m', 'Which gives a happens before edge?', ['time.Sleep', 'mu.Unlock() then mu.Lock()', 'A for loop', 'fmt.Println'], 1, 'Sync primitives.', 'Sleep orders nothing.')
K.quiz('m', 'Why can a loop on a plain flag never end?', ['It always ends', 'The compiler may keep the flag in a register and never reload it', 'The GC stops it', 'Channels block it'], 1, 'No sync, no reload.', 'Only synchronised reads must see new writes.')
K.quiz('m', 'How do you stop the leaky fetch from leaking?', ['Bigger stack', 'Give it a buffered channel of 1 or a select on ctx.Done()', 'Call runtime.GC', 'Use a mutex'], 1, 'A way out.', 'Then the send can always finish.')
K.quiz('m', 'What does synctest.Test give a test (Go 1.25)?', ['More CPUs', 'A bubble with a fake clock that jumps when all goroutines block', 'Real sleeps', 'Race detection'], 1, 'Fake time.', 'Timeout tests run instantly and deterministically.')
K.quiz('h', 'Which Go release made the goroutineleak profile generally available?', ['Go 1.21', 'Go 1.27', 'Go 1.18', 'Go 1.14'], 1, 'Newest.', 'Go 1.27.')
K.quiz('h', 'What does the memory model promise for race free programs?', ['Nothing', 'Sequentially consistent behaviour', 'Faster code', 'No deadlocks'], 1, 'DRF-SC.', 'They behave as if executed one step at a time in some order.')
K.quiz('x', 'Interview: is a "benign" data race on a counter acceptable in Go?', ['Yes if rare', 'No, any race makes behaviour undefined in practice and -race fails the tests', 'Only for ints', 'Only on 64 bit'], 1, 'No benign races.', 'Use atomic.Int64 instead.')

K.calc('e', '5 leaky and 5 safe goroutines start. How many remain after they all had time to run?', '5', 'Only the leaky ones.', ['Safe ones finish their buffered send.', 'Leaky ones block forever.', eq('5')], check=5)
K.calc('e', 'Each leaked goroutine holds at least a 2 KB stack. 5 leaks hold at least how many KB?', '10', 'Multiply.', ['5 &times; 2 KB.', 'More if they point at data.', eq('10 KB')], check=10)
K.calc('m', 'One leak per request, 100 requests per second, for one hour. How many leaked goroutines?', '360000', 'Rate times time.', ['100 &times; 3600 s.', 'Never cleaned up.', eq('360000')], check=360000)
K.calc('m', 'Those leaks at 2 KB each. About how many MB?', '720', 'Multiply and convert.', ['360000 &times; 2 KB = 720000 KB.', '/ 1000.', eq('about 720 MB')], check=720, tol=10)
K.calc('h', 'A synctest test sleeps 4 s, then 1 s, with a fake clock. Real seconds taken (to the nearest whole second)?', '0', 'Fake time.', ['The bubble clock jumps.', 'No real waiting.', eq('about 0 s')], check=0)
K.calc('h', 'The same test with real sleeps. Seconds?', '5', 'Add.', ['4 + 1.', 'Real clock.', eq('5 s')], check=5)

K.must('Memory model', 'Use channels, mutexes, Once or atomics to order shared access. Race free means sequentially consistent.')
K.must('Rules', 'send before receive completes, close before zero receive, Unlock before next Lock, go before f starts.')
K.must('Publish', 'Write data, then close(done) or send. Reader receives first, then reads.')
K.must('Leaks', 'Buffer of 1 for one answer, select on ctx.Done(), close what others range over. pprof goroutine and goroutineleak (1.27).')
K.must('Testing', 'go test -race in CI. testing/synctest (1.25) for timeouts without real sleeps.')

T = K.topic(
    slug='go-memmodel', topic='go-memmodel', step=(3, 'Patterns and the memory model', 'go-c3', 'Worker pools, fan in, limits, the memory model and leaks.', 'Advanced'),
    title='The memory model, leaks and testing concurrency', short='Memory model', badge='3.2', minutes=45,
    lead='Know when one goroutine is guaranteed to see what another wrote, publish data safely, find and fix goroutine leaks, and test timing with synctest.',
    desc='Go memory model, happens before, synchronized before, data race free, publishing data, close channel, goroutine leak, pprof goroutine profile, goroutineleak profile Go 1.27, race detector, testing/synctest Go 1.25, fake clock',
    summary='Happens before, safe publishing, goroutine leaks, -race and synctest.',
    keywords=['memory model', 'happens before', 'leak', 'synctest', 'race'],
    recap='<p>A goroutine only sees what another wrote through synchronisation. Synchronise every shared access, give every goroutine an exit, and test with -race and synctest.</p>',
    added='2026-12-03')
