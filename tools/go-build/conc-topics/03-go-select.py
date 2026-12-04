# Concurrency 1.3: select, timeouts and tickers. Checked against the Go specification (select statements: if several
# cases can proceed a uniform pseudo random choice is made, default runs when none can, select {} blocks forever), the
# time package docs (After, NewTimer, NewTicker, and the Go 1.23 change that unreferenced timers and tickers are garbage
# collected and their channels are unbuffered), and Go Concurrency Patterns (timeouts, quit channels, nil channels).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-select')
K = Kit()

K.lesson('what', 'select: wait for whichever comes first', f'''
{talk('select is like a switch for channels. It waits on several sends or receives at once and runs the first one that can go. Think of a shop assistant watching the front door, the phone, and the clock on the wall: whichever needs attention first gets it. If two are ready at the same moment, Go picks one at random, so no channel gets ignored forever. Change what is ready in the animation and watch the choice.')}
{viz('goselect')}
{gorun('first', """
package main

import (
	"fmt"
	"time"
)

func server(name string, delay time.Duration, out chan<- string) {
	time.Sleep(delay)
	out <- name
}

func main() {
	a := make(chan string, 1)
	b := make(chan string, 1)
	go server("mirror-1", 30*time.Millisecond, a)
	go server("mirror-2", 10*time.Millisecond, b)

	select {
	case name := <-a:
		fmt.Println("fastest:", name)
	case name := <-b:
		fmt.Println("fastest:", name)
	}
}
""", {15: 'Buffered by 1, so the slower server can still send and finish after we stop listening.',
      20: 'select waits on both receives at once.',
      23: 'mirror-2 answers first, after 10 ms, so this case runs.'})}
''', kw=['select', 'multiplexing', 'first response', 'random choice'])

K.lesson('timeout', 'Timeouts and default', f'''
{talk('Waiting forever is dangerous: a slow network call can freeze a whole program. Add a case that receives from time dot After and you have a timeout. The case fires when the time is up, if nothing else came first. A default case is different. It runs straight away when nothing is ready, so select never waits at all. That turns a send or receive into a try, which is handy for dropping messages when a queue is full.')}
{gorun('timeout', """
package main

import (
	"fmt"
	"time"
)

func slowQuery(out chan<- string) {
	time.Sleep(50 * time.Millisecond)
	out <- "rows"
}

func main() {
	res := make(chan string, 1)
	go slowQuery(res)
	select {
	case r := <-res:
		fmt.Println("got", r)
	case <-time.After(20 * time.Millisecond):
		fmt.Println("timed out after 20ms")
	}

	queue := make(chan int, 2)
	dropped := 0
	for i := 1; i <= 5; i++ {
		select {
		case queue <- i:
		default:
			dropped++
		}
	}
	fmt.Println("queued", len(queue), "dropped", dropped)
}
""", {19: 'time.After returns a channel that gets a value after 20 ms.',
      20: 'The query needs 50 ms, so the timeout wins.',
      26: 'Try to send. If the buffer is full, default runs instead of waiting.',
      28: 'Count what could not be queued.'})}
{note('In a long loop prefer context deadlines or a single time.NewTimer over calling time.After on every pass. Since Go 1.23 unused timers are garbage collected, so time.After no longer leaks, but a timer you reuse is still clearer.', 'tip')}
''', kw=['timeout', 'time.After', 'default case', 'non blocking send', 'drop when full'])

K.lesson('ticker', 'Tickers and quit channels', f'''
{talk('A ticker sends the time on its channel again and again at a fixed interval, like a metronome. Put it in a select loop with a quit channel and you have a background job that runs every few seconds until someone tells it to stop. A closed channel is always ready to receive, which makes close of done a perfect way to tell many goroutines to stop at once.')}
{gorun('ticker', """
package main

import (
	"fmt"
	"time"
)

func heartbeat(done <-chan struct{}, beats chan<- int) {
	t := time.NewTicker(10 * time.Millisecond)
	defer t.Stop()
	n := 0
	for {
		select {
		case <-t.C:
			n++
		case <-done:
			beats <- n
			return
		}
	}
}

func main() {
	done := make(chan struct{})
	beats := make(chan int)
	go heartbeat(done, beats)
	time.Sleep(55 * time.Millisecond)
	close(done)
	fmt.Println("enough beats:", <-beats >= 3)
}
""", {9: 'A ticker fires every 10 ms. Stop it when finished.',
      14: 'Each tick, do the periodic work.',
      16: 'done closed: report and leave the loop.',
      27: 'close(done) is seen by every goroutine waiting on it.',
      28: 'About 5 beats. Timing varies a little, so we only check that some happened.'})}
''', kw=['ticker', 'time.NewTicker', 'quit channel', 'done channel', 'close to broadcast', 'periodic job'])

K.lesson('nilcase', 'Merging channels with the nil trick', f'''
{talk('Here is a neat trick. A nil channel blocks forever, so a select case on a nil channel can never run. When one of your input channels is closed, set your variable to nil and that case switches itself off, while the loop keeps reading the other. This is how you merge two streams until both are finished.')}
{gorun('merge', """
package main

import "fmt"

func send(vals []int, out chan<- int) {
	for _, v := range vals {
		out <- v
	}
	close(out)
}

func main() {
	a, b := make(chan int), make(chan int)
	go send([]int{1, 2, 3}, a)
	go send([]int{10, 20}, b)
	sum, count := 0, 0
	for a != nil || b != nil {
		select {
		case v, ok := <-a:
			if !ok {
				a = nil
				continue
			}
			sum += v
			count++
		case v, ok := <-b:
			if !ok {
				b = nil
				continue
			}
			sum += v
			count++
		}
	}
	fmt.Println(count, "values, sum", sum)
}
""", {17: 'Keep going while at least one input is still open.',
      21: 'a is closed: set it to nil so this case never fires again.',
      25: 'Order between a and b varies, but the sum is always the same.'})}
''', kw=['nil channel', 'merge channels', 'fan in', 'disable select case'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Use select to wait on two channels.</p>',
        '<p>Timeouts with time.After, default for non blocking work, tickers.</p>',
        '<p>Quit channels, close to broadcast, the nil channel trick, fairness by random choice.</p>',
        '<p>Timer internals and the Go 1.23 timer changes, select cost with many cases, and reflect.Select for a dynamic number of channels.</p>')}
{grow('Wait on many channels.', 'Add timeouts and stops.', 'Build robust event loops.')}
{task('race2', 'e', 'Pick the fast answer', '<p>Two goroutines answer after 10 ms and 40 ms. Use select to print only the first, <code>fast</code>.</p>', """
package main

import (
	"fmt"
	"time"
)

func answer(s string, d time.Duration, out chan<- string) {
	time.Sleep(d)
	out <- s
}

func main() {
	out := make(chan string, 2)
	go answer("slow", 40*time.Millisecond, out)
	go answer("fast", 10*time.Millisecond, out)
	fmt.Println("?")
}
""", """
package main

import (
	"fmt"
	"time"
)

func answer(s string, d time.Duration, out chan<- string) {
	time.Sleep(d)
	out <- s
}

func main() {
	out := make(chan string, 2)
	go answer("slow", 40*time.Millisecond, out)
	go answer("fast", 10*time.Millisecond, out)
	select {
	case s := <-out:
		fmt.Println(s)
	case <-time.After(time.Second):
		fmt.Println("timeout")
	}
}
""", 'fast\n', 'One channel is enough here: the first value to arrive wins. Add a timeout case.')}
''', kw=['beginner', 'expert', 'fastest answer'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>select</b> waits on many channel operations and runs the first ready one. Ties are random.',
    '<b>Timeouts</b>: case &lt;-time.After(d). <b>default</b> makes select non blocking.',
    '<b>Tickers</b> repeat. Stop them with defer t.Stop(). close(done) tells everyone to stop.',
    '<b>nil channels</b> switch a case off, which merges streams cleanly.',
    '<b>select {{}}</b> blocks forever.'],
    'Concurrency 2.1: the sync package and the race detector.')}
''', kw=['summary'])

K.quiz('e', 'What does select do?', ['Sorts channels', 'Waits on several channel operations and runs one that is ready', 'Closes channels', 'Creates goroutines'], 1, 'Switch for channels.', 'First ready case wins.')
K.quiz('e', 'How do you add a 2 second timeout to a select?', ['timeout 2', 'case <-time.After(2 * time.Second):', 'select(2)', 'sleep(2)'], 1, 'A timer channel.', 'time.After gives a channel.')
K.quiz('e', 'When does default run?', ['Always', 'When no other case is ready', 'Last', 'Never'], 1, 'Nothing ready.', 'It makes select non blocking.')
K.quiz('e', 'What is a ticker?', ['A one off timer', 'A channel that gets the time at a fixed interval', 'A counter', 'A mutex'], 1, 'Repeats.', 'time.NewTicker(d).C.')
K.quiz('m', 'Two cases are ready. Which runs?', ['The first written', 'One chosen at random', 'Both', 'The last'], 1, 'Fairness.', 'A uniform pseudo random choice.')
K.quiz('m', 'Why is closing done a good stop signal?', ['It is fast', 'A closed channel is ready for every receiver, so all goroutines see it', 'It frees memory', 'It sends true'], 1, 'Broadcast.', 'One close wakes everyone.')
K.quiz('m', 'What does a select case on a nil channel do?', ['Panics', 'Never runs', 'Runs first', 'Returns zero'], 1, 'Blocked forever.', 'Used to switch a case off.')
K.quiz('m', 'What does select {} do?', ['Nothing, returns', 'Blocks forever', 'Panics', 'Loops'], 1, 'No cases.', 'It blocks the goroutine forever.')
K.quiz('h', 'Why defer t.Stop() for a ticker?', ['Style', 'To release the ticker when the loop ends', 'It is required by the compiler', 'To reset it'], 1, 'Cleanup.', 'Stop says you are done with it.')
K.quiz('h', 'A send case with default and a full buffer. What happens?', ['Blocks', 'default runs and the value is not sent', 'Panics', 'Buffer grows'], 1, 'Try send.', 'Used to drop work when busy.')
K.quiz('x', 'Interview: how do you wait for the first of N servers to answer?', ['Call them one by one', 'Start N goroutines writing to one buffered channel and receive once, with a timeout in select', 'Use a mutex', 'Poll in a loop'], 1, 'Buffered so the losers can finish.', 'A buffer of N avoids leaking the slower goroutines.')

K.calc('e', 'mirror-1 answers in 30 ms, mirror-2 in 10 ms. After how many ms does select finish?', '10', 'The faster.', ['10 &lt; 30.', 'First ready wins.', eq('10 ms')], check=10)
K.calc('e', 'Queue capacity 2, 5 try sends with default, nobody receives. How many dropped?', '3', 'Capacity limits.', ['2 fit.', '5 - 2.', eq('3 dropped')], check=3)
K.calc('m', 'A ticker of 10 ms runs for 55 ms. How many ticks at most?', '5', 'Floor of 55 / 10.', ['Ticks at 10, 20, 30, 40, 50.', '60 is too late.', eq('5 ticks')], check=5)
K.calc('m', 'merge of [1 2 3] and [10 20]. What is the sum?', '36', 'Add all.', ['1 + 2 + 3 = 6.', '10 + 20 = 30.', eq('36')], check=36)
K.calc('h', 'Two ready cases chosen at random 1000 times. About how many times does the first win?', '500', 'Half.', ['Uniform choice.', '1000 / 2.', eq('about 500')], check=500)
K.calc('h', 'A query takes 50 ms, the timeout is 20 ms. How many ms does the caller wait?', '20', 'The timeout fires.', ['20 &lt; 50.', 'The timeout case runs.', eq('20 ms')], check=20)

K.must('select', 'Waits on many channel operations. First ready case runs. Ties are uniform random.')
K.must('Timeouts', 'case <-time.After(d). Prefer context deadlines in servers.')
K.must('default', 'Runs when nothing is ready. Non blocking send and receive.')
K.must('Tickers and stop', 'time.NewTicker with defer Stop. close(done) to broadcast stop.')
K.must('nil channels', 'Block forever. Set a closed input to nil to switch its case off.')

T = K.topic(
    slug='go-select', topic='go-select', step=(1, 'Goroutines and channels', 'go-c1', 'Goroutines, channels and select.', 'Intermediate'),
    title='select, timeouts and tickers', short='select', badge='1.3', minutes=40,
    lead='Wait on several channels at once with select: the first answer wins, timeouts stop endless waits, default makes it non blocking, and tickers drive periodic work.',
    desc='Go select statement, multiple channels, random choice, timeout, time.After, default case, non blocking send, ticker, time.NewTicker, quit channel, done channel, nil channel trick, merge channels',
    summary='select, timeouts, default, tickers, quit channels and nil channels.',
    keywords=['select', 'timeout', 'time.After', 'ticker', 'default'],
    recap='<p>select lets a goroutine react to whichever channel is ready first. Add timeouts and stop channels so nothing waits forever.</p>',
    added='2026-12-03')
