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
<h3>Two postcards from one holiday</h3>
<p>Your friend is on holiday. On Monday they send a postcard, &ldquo;I have broken my arm.&rdquo; On Wednesday a second one, &ldquo;Everything is fine again.&rdquo; You get the one from Wednesday first. The one from Monday arrives on Saturday. For your friend the order was clear. For you it was the other way round, and for a whole weekend you were worried.</p>
<p>Within one goroutine everything happens in the order in which you wrote it. But another goroutine that is looking on from the outside sees the postcards arrive. And these can overtake one another.</p>
<h3>Who mixes it up</h3>
<p>Two are to blame, and both mean well. The compiler rearranges lines if it makes no difference to the goroutine itself. And each core of the processor has its own notepad, the cache, on which it writes first, before it goes to the big blackboard at some point. What stands on the notepad of core 1 is not seen by core 2.</p>
<p>As long as only one works, nobody notices any of it. This is why you have never heard of it.</p>
{viz('gohb')}
<h3>Ready does not mean ready</h3>
<p>In the animation A writes 42 into <code>data</code> and then sets <code>ready = true</code>. B waits until ready is true, and then reads data. It sounds watertight. With a plain variable it is not. B may see the &ldquo;ready&rdquo;, and the 42 is still on the way. So B reads 0. Or the compiler sees that B looks at the same variable again and again, thinks, &ldquo;It does not change here after all,&rdquo; and looks only once. Then B waits for ever.</p>
<p>Now switch over to the channel. <code>close(done)</code> in A, <code>&lt;-done</code> in B. Now it is guaranteed that B sees the 42. Take the atomic and the mutex as well. All three work. Only the plain variable does not.</p>
<h3>What &ldquo;happens before&rdquo; means</h3>
<p>A channel is not only a place for handing something over. It is a registered letter. Whoever receives it can be sure that everything the sender did before sending has arrived as well. This connection is called &ldquo;happens before&rdquo;, and Go has a short, precise list of where it exists.</p>
{table(['Event in goroutine A', 'is synchronized before', 'event in goroutine B'], [
    ['<code>ch &lt;- v</code>', '', 'the matching <code>&lt;-ch</code> completes'],
    ['<code>close(ch)</code>', '', 'a receive that returns because ch is closed'],
    ['<code>mu.Unlock()</code>', '', 'the next <code>mu.Lock()</code> returns'],
    ['<code>once.Do(f)</code> finishing f', '', 'any <code>once.Do</code> returning'],
    ['an atomic write', '', 'an atomic read that sees it'],
    ['<code>go f()</code> statement', '', 'the start of f']])}
<h3>Reading the table with an example</h3>
<p>Take the line with the mutex. A takes the lock, writes three things, and gives it back. B takes the lock after that. Then B sees all three, completely. Not two of them. And everything that A did before that too, even outside the lock.</p>
<p>You do not have to learn the list by heart. It contains what you would expect anyway: channel, lock, Once, atomic, starting a goroutine. The important thing is what does not stand there. A <code>time.Sleep</code> does not. &ldquo;But it is always finished after a second&rdquo; is no connection. Two postcards can overtake each other even after a week.</p>
{note('The memory model has a simple promise: if your program has no data races, it behaves as if the goroutines took turns, one statement at a time. So the practical rule is not to be clever: synchronise every shared access.', 'tip')}
<h3>An example with two variables</h3>
<p>Imagine A writes x = 1 and then y = 1. B reads y first and then x. Which pairs are possible?</p>
<p>B sees y = 0 and x = 0: it was there before A. y = 0 and x = 1: it was there in between. y = 1 and x = 1: it came afterwards. And y = 1 and x = 0? According to common sense this cannot be. If y is already written, then x must have been written long ago. But on many processors precisely this happens, because the notepad with the x is still on the way while the y has already arrived.</p>
<p>If you have understood this fourth case, then you have understood this chapter. Everything else follows from it. One cannot think about concurrent programs as if there were one big clock at which everybody is looking. There is no such clock. There are only letters between the individual ones.</p>
''', kw=['memory model', 'happens before', 'synchronized before', 'reordering', 'visibility', 'sequential consistency'])

K.lesson('publish', 'Publishing data safely', f'''
<h3>The paint on the bench</h3>
<p>A man paints a park bench. Then he hangs a sign on it, &ldquo;Dry, please sit down.&rdquo; He hangs it up only when it is really dry. Whoever sees the sign can sit down without checking with their finger.</p>
<p>If he hung up the sign first and then painted, or if the sign could fly there faster than the paint dries, it would be worth nothing.</p>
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
<h3>Going through the four lines</h3>
<p><code>load</code> writes the port, 8080, and Debug, true. Only then does it call <code>close(ready)</code>. main stands at <code>&lt;-ready</code> and waits. As soon as it goes on, both values are there for certain. <code>8080 true</code>.</p>
<p>The order in <code>load</code> is everything. If the close stood at the top, the program would mostly still work. It would be a race that one does not see.</p>
<p>Why close and not send? Because with it any number of readers can be woken. If tomorrow ten goroutines are waiting for the configuration, not a single line has to be changed.</p>
<h3>Best of all: never touch it again</h3>
<p>After the sign is hanging there, nobody paints the bench any more. This is the second half of the trick. As long as nobody writes to the configuration after that, everybody can read it as often as they like, without any lock.</p>
<p>If a new version comes during operation, then do not change the old one. Build a completely new one beside it, and then swap the pointer over in one step, <code>atomic.Pointer[Config]</code>. Whoever is still reading the old one reads it to the end. Whoever comes next gets the new one. Nobody ever sees half of each. Large systems that change their settings without a restart work precisely like this.</p>
<h3>The frequent case: loading only when somebody asks</h3>
<p>Something is expensive to create and is not always needed, a connection to a database for instance. One would like to create it when the first one asks. People write <code>if db == nil {{ db = connect() }}</code>. You recognise the kitchen note with the eggs. Two see nil, both connect.</p>
<p>Then they add a lock, and because the lock costs time, a clever person checks for nil before it and takes the lock only if it is nil. This looks right, was printed in books, and is wrong. The one who only looks can see a pointer that is no longer nil, while what it points to is not completely there yet. The sign is hanging, the paint is wet.</p>
<p>In Go take <code>sync.OnceValue</code> for this. In it somebody has thought of everything, and it is quick as well. Whoever wants to build it themselves needs an atomic for the pointer, and then it is three lines longer and has to be explained to everybody.</p>
''', kw=['publish data', 'close channel', 'ready signal', 'safe initialisation'])

K.lesson('leaks', 'Goroutine leaks', f'''
<h3>The people waiting at the wrong platform</h3>
<p>A man is standing on platform 9. The train that he wants was moved to platform 3 at noon. Nobody told him. He stands there. He is not in anybody&rsquo;s way, he does not complain. In the evening there are 40 like him, and now one can hardly get past.</p>
<p>A goroutine that waits for something that never comes is such a man. It costs 2 kilobytes, perhaps a bit more if it is holding on to something large. One is nothing. One per request, at 100 requests per second, are 8.6 million per day, at least 17 gigabytes.</p>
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
<h3>Five of ten</h3>
<p>The program starts ten. Five get a channel without a place, five one with one place. Nobody ever receives. After 30 milliseconds it counts. 5 are left over. Those with a place have put down their result and have gone home. The others stand there holding their 42.</p>
<p>The difference in the code is one character, <code>make(chan int, 1)</code>. And notice that Go says nothing. No error, no message, because main is still moving. The program works perfectly. Only that every few days somebody has to restart the server, and nobody knows why. &ldquo;It just needs it now and then.&rdquo;</p>
<h3>How to find it</h3>
{sh(['$ go test -race ./...            # find data races while tests run',
     '$ curl localhost:6060/debug/pprof/goroutine?debug=1   # see where goroutines are stuck',
     '$ curl localhost:6060/debug/pprof/goroutineleak       # Go 1.27: goroutines the GC proved can never wake'], title='Finding races and leaks')}
<p>The first line looks for races during the tests. The second asks a running server to list all of its goroutines, sorted by the place at which they are waiting. If it says there &ldquo;4,812 at fetch.go line 31&rdquo;, then you do not have to look any further.</p>
<p>The third is new since Go 1.27. The garbage collector knows which channels are still known to anybody at all. If somebody is waiting at a channel that nobody else can reach any more, then it will certainly never wake up. These are precisely the ones it lists. It is as if somebody checked in the timetable which trains no longer run, and then walked along the platforms.</p>
<h3>How it does not happen in the first place</h3>
<p>Three ways out, and one of them always fits. A place to put it down. A <code>select</code> with <code>ctx.Done()</code>. Or closing the channel for which somebody is waiting. When you write a <code>go</code>, say in one sentence how it ends. You read this sentence in the last chapter, and it is the best remedy against platform 9.</p>
<h3>A test that looks for leaks</h3>
<p>One can build this into the tests. Before the test count how many goroutines there are, after it wait for a moment and count again. If there are more than before, then the test fails. The package <code>go.uber.org/goleak</code> does this and also says at which line they are standing. One line in <code>TestMain</code>, and it applies to the whole package.</p>
<p>With <code>synctest</code>, which comes in the next section, it is built in. If at the end of the test there is still somebody on the stage who can never go home, then the test fails by itself. &ldquo;Deadlock: main bubble goroutine has exited but blocked goroutines remain.&rdquo; A leak that turns up in the test never gets to a customer.</p>
''', kw=['goroutine leak', 'blocked forever', 'NumGoroutine', 'pprof goroutine', 'goroutineleak profile', 'Go 1.27'])

K.lesson('test', 'Testing concurrent code with synctest', f'''
<h3>The clock in the theatre</h3>
<p>In a play it says, &ldquo;Four hours later.&rdquo; In the auditorium nobody waits for four hours. On the stage somebody turns the hands of the big clock, the light gets darker, and all the actors behave as if it were evening.</p>
<p>Tests with time have been a nuisance for as long as there have been tests. If you want to check whether something stops after 5 seconds, you had to wait 5 seconds. With 200 such tests a quarter of an hour. So one took 50 milliseconds instead of 5 seconds. And then on a slow computer it was sometimes 60, and the test was red without a reason.</p>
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
<h3>Going through the test</h3>
<p><code>synctest.Test</code> puts up a stage. Everything that is started inside lives by the stage clock. <code>time.Sleep(4 * time.Second)</code> takes no time at all. The clock is turned on.</p>
<p>When is it turned? Only when all are standing still and waiting. As long as somebody is still doing something, it stays at the same time. <code>synctest.Wait()</code> says, &ldquo;Wait until all are standing in their places.&rdquo; After that one can look without anything still moving.</p>
<p>After four seconds it must not be over yet. After one more it must. Precisely 5, not &ldquo;about 5&rdquo;. And the whole thing takes a thousandth of a second, each time with the same result, on every computer.</p>
<h3>What does not belong on the stage</h3>
<p>Real network, real files, anything that comes in from the street outside. For this the stage clock does not apply. If your code talks to a server, put something in its place that lives on the stage. For this there are the interfaces, and there is <code>net.Pipe</code>, a connection that begins and ends in the same program.</p>
<p>Since Go 1.25 it belongs to the standard library. In older projects you will find libraries with a &ldquo;fake clock&rdquo; that one has to pass through everywhere by hand. This is no longer necessary.</p>
<h3>What people test with it</h3>
<p>Three examples that you will need sooner or later. Trying again with growing pauses: check that there really are pauses of 1, 2 and 4 seconds, and not 1, 1 and 1. On the stage you write down the time at each attempt and compare it at the end, exactly to the billionth of a second.</p>
<p>A cache in which entries expire after an hour: put something in, let 59 minutes pass, it has to be there. One more minute, it has to be gone. Nobody would ever write this test with a real clock.</p>
<p>A heartbeat every 30 seconds: let ten minutes pass and count. There have to be precisely 20. You remember the ticker, where one could only say &ldquo;at least 3&rdquo;. On the stage one can say exactly how many.</p>
''', kw=['testing/synctest', 'Go 1.25', 'fake clock', 'flaky tests', 'synctest.Wait', 't.Context'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Never share a variable between goroutines without a channel, mutex or atomic.</p>',
        '<p>Run go test -race, publish data with close or channels, give every goroutine an exit.</p>',
        '<p>The happens before rules, finding leaks with pprof and the goroutineleak profile, synctest for timing tests.</p>',
        '<p>How the memory model maps to CPU memory ordering, why benign races do not exist in Go, and how the race detector (ThreadSanitizer) works.</p>')}
{grow('Avoid races.', 'Prove code is safe.', 'Test and debug concurrency.')}
<h3>Three programs, one question</h3>
<p>First: goroutine A fills a map, main waits with a WaitGroup, then main reads the map. Allowed? Done happens before the Wait returns. So yes, without any lock.</p>
<p>Second: A counts up a number, main prints it every second. No channel, no lock. Allowed? No. There is no connection. In practice one will mostly see a number that is about right, and precisely this makes it dangerous. An atomic is enough.</p>
<p>Third: main fills a slice and then starts ten goroutines that only read it. Allowed? Starting happens before the beginning of the goroutine. So all ten see it complete. As long as nobody writes any longer, yes.</p>
<p>With each of them the question was the same: where is the registered letter between writing and reading? If you can put your finger on it, it is good. If you cannot, it is not, no matter how often it has worked.</p>
<h3>A second example: the lighthouse tender at Cape Agulhas</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the southern tip of Africa, at Cape Agulhas, there were two lighthouse keepers in the last century, one in the tower and one at the harbour, Mr Swart and Mr Daniels. Mr Swart writes the weather on a slate at the foot of the tower. Mr Daniels looks at it through a telescope and tells the boats.</p>
<p>One morning on the slate it says, &ldquo;Wind: 3, Swell:&rdquo; and below it still the number from yesterday, 1. Mr Swart had not finished writing. Mr Daniels reads 3 and 1 and lets two boats out. The swell was 5. Both came back, with wet and very angry men in them. &ldquo;It said 1.&rdquo; &ldquo;I was still writing!&rdquo;</p>
<p>They think of a flag. If the red flag is up, the slate is finished. Mr Swart writes, then raises the flag. It works until one day with fog. Then Mr Daniels sees the flag, but the slate is still in the mist, and what he believes he is reading is what he read yesterday. The flag was faster than the slate.</p>
<p>After this a boy runs. He gets the slate handed to him when it is finished, and carries it over. If the boy is standing in front of Mr Daniels, then the slate is there too, it cannot be otherwise. He carries it in his hand. &ldquo;It is slower,&rdquo; says Mr Swart. &ldquo;It is right,&rdquo; says Mr Daniels.</p>
<p>When the weather changes during the day, Mr Swart does not wipe out anything on the slate that is over there. He takes a second one, writes everything anew, and sends the boy off with it. For a moment there are two slates in the harbour. Whoever has just been looking at the old one finishes looking.</p>
<p>In winter a second boy is told to wait at the pier for a supply ship. &ldquo;Bring us the post as soon as it comes.&rdquo; The ship has been taken out of service, but nobody has told the boy. In the evening he is still sitting there. The next day a new boy is sent, &ldquo;Go and see whether the ship is coming,&rdquo; and the first one is still there. On Friday there are four of them. They have made a fire and are cooking fish. &ldquo;Why did you not come back?&rdquo; &ldquo;Nobody said until when.&rdquo;</p>
<p>At the lighthouse school in Cape Town the trainees learn how to change the lamp when it goes out after 2,000 hours. In the first course the teacher really did have them wait. In the second he turned the counter up by hand to 1,999, and everybody stood ready.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I know how my processor works, so I know that here nothing can happen.&rdquo; You know your processor. You do not know the one in the telephones on which your program will be running next year. ARM rearranges more than Intel does. And you do not know the compiler of the next version. The text with the rules of Go begins with some good advice from its authors: if you have to read the rest of this document in order to understand your program, you are being too clever. Don&rsquo;t be clever.</p>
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
<p>Write two sentences on two slips of paper, &ldquo;The cake is finished&rdquo; and &ldquo;It has been moved to the cellar&rdquo;, and give them to two different people who are to bring them to a third. In which order do they arrive? What would you have to do so that the second one can never arrive before the first? Your answers will be a letter with both, or one person who carries both. These are the lock and the channel.</p>
<p>And say for each: a Sleep of one second, a close, an atomic Store. Which of them make a connection? The last two.</p>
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
