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
<h3>One woman at the reception</h3>
<p>At the reception of a small clinic there is one woman. There is a door, a telephone, and a fax that sometimes rattles. She does not look at the door for an hour and then at the telephone for an hour. She sits there, does nothing, and whatever makes itself heard first gets her attention.</p>
<p>With what you know up to now this does not work. <code>&lt;-door</code> waits at the door. If the telephone rings in the meantime, nobody hears it. For this there is <code>select</code>. It waits at several channels at the same time and takes the first from which something comes.</p>
{viz('goselect')}
<h3>Who gets their turn</h3>
<p>In the animation both have something ready, orders and chat. What does Go do? It throws dice. Not the topmost first, as with a switch. Change the roll and see that the other one gets its turn.</p>
<p>Why dice? Imagine that the woman always took the telephone first if both make themselves heard at the same time. On a day on which the telephone never stops ringing, somebody would be standing at the door until the evening. With dice it is fair in the long run, and nobody can starve.</p>
<p>Now untick both. Nothing is ready. select waits. After 300 milliseconds something comes on chat, and it takes that. Set this to 1,500 while the timeout is at 1,000. Now the clock wins.</p>
<p>And tick the default. Now it does not wait at all. Nothing there, so do the other thing and go on.</p>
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
<h3>Two servers in a race</h3>
<p>The program asks two servers the same thing. mirror-1 needs 30 milliseconds, mirror-2 needs 10. select waits for both and takes the first that answers: <code>fastest: mirror-2</code>. The user never learns that one of the two was slow today.</p>
<p>Large companies do this on purpose. One asks, waits a short moment, and if nothing has come, one asks a second one and takes whichever is there first. It costs a few more requests, and the slowest cases vanish.</p>
<p>Look at the <code>1</code> in <code>make(chan string, 1)</code>. mirror-1 will answer as well, after 30. But nobody is listening any longer. Without a shelf it would stand at the hatch for ever with its answer. With one place it puts it down and goes home. This single number is the difference between a clean program and a leak.</p>
<h3>Reading it like a sentence</h3>
<p>A select looks like a switch, but there are no values behind <code>case</code>. There are actions there. <code>case name := &lt;-a:</code> means: if something can be received from a, then take it, call it name, and do what stands here. <code>case out &lt;- v:</code> means: if somebody is ready to take v, then give it to them. One can mix both in a single select, receiving from one and sending to another.</p>
<p>Only one of them is carried out. The others are as if they had never been there. Nothing is taken out and thrown away. In the animation it says, &ldquo;The other value stays in its channel for next time.&rdquo; Whoever wants to deal with everything puts the select into a <code>for</code>. In practice there is nearly always one around it.</p>
<p>And one more small thing. <code>break</code> inside a select only leaves the select and not the loop around it. This surprises everybody once. Use <code>return</code>, or give the loop a name.</p>
''', kw=['select', 'multiplexing', 'first response', 'random choice'])

K.lesson('timeout', 'Timeouts and default', f'''
<h3>Waiting for the bus</h3>
<p>You are waiting for the bus. Five minutes, ten. At some point you say, &ldquo;If it is not here by quarter past, I am taking a taxi.&rdquo; You are now waiting for two things: for the bus, and for a quarter past. Whichever comes first decides.</p>
<p>Without such a limit there are people who stand at a stop at which no bus has been running since Monday.</p>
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
<h3>The query that takes too long</h3>
<p>The query needs 50 milliseconds. <code>time.After(20 * time.Millisecond)</code> gives you a channel into which something falls after 20. select waits for both. After 20 the clock rings. &ldquo;timed out after 20ms&rdquo;.</p>
<p>What happens to the query? It goes on running. Nobody has told it that nobody is interested any longer. After 50 it puts its result on the shelf and is gone. This is all right here. With an expensive query one would want to stop it. For this there is the context, two chapters further on.</p>
<p>How long should a limit be? Look at how long it normally takes. If 99 of 100 answers are there after 80 milliseconds, then 200 to 300 are a good beginning. Two seconds feel like an eternity to somebody in front of a screen, and 30 seconds, which is what is set in many places, mean in practice &ldquo;never&rdquo;.</p>
<h3>Trying it with default</h3>
<p>In the second half there is a waiting room with two chairs. Five people come, 1 to 5. Nobody is called in. Number 1 and number 2 sit down. For 3, 4 and 5 there is no chair. Without <code>default</code> number 3 would stand in the door and block everything. With default they are told, &ldquo;Sorry, full&rdquo;, and they are counted. <code>queued 2 dropped 3</code>.</p>
<p>Turning somebody away sounds harsh. But a server that accepts everything gets slower and slower under load until nobody gets anything any more. One that says &ldquo;please come back later&rdquo; to three people serves the other two properly.</p>
{note('In a long loop prefer context deadlines or a single time.NewTimer over calling time.After on every pass. Since Go 1.23 unused timers are garbage collected, so time.After no longer leaks, but a timer you reuse is still clearer.', 'tip')}
<h3>A limit for everything or for each step</h3>
<p>There are two kinds of limit, and it is easy to mix them up. Say that you are reading ten messages in a loop and in each round there is <code>time.After(1 * time.Second)</code>. Then the clock starts anew each time. If each message takes 0.9 seconds, the whole thing takes 9 seconds, and no limit was ever reached.</p>
<p>If you want to say, &ldquo;The whole thing at most 1 second&rdquo;, then wind up the clock once before the loop, <code>limit := time.After(1 * time.Second)</code>, and in the loop wait for <code>limit</code>. Both are useful. A film that is being streamed needs a limit per piece, as the whole takes two hours. A page that somebody is waiting for needs a limit for everything. Decide it, and write it in the name of the variable.</p>
''', kw=['timeout', 'time.After', 'default case', 'non blocking send', 'drop when full'])

K.lesson('ticker', 'Tickers and quit channels', f'''
<h3>The night watchman</h3>
<p>A night watchman makes his round every hour. It goes on like this until somebody comes in the morning and says, &ldquo;You can go home.&rdquo; So he too waits for two things. For the next full hour and for the relief.</p>
<p><code>time.NewTicker</code> is a clock that strikes again and again. Together with a channel for stopping, it makes a job that runs in the background.</p>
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
<h3>Counting the beats</h3>
<p>Every 10 milliseconds the ticker strikes, and n goes up by one. After 55 milliseconds main calls <code>close(done)</code>. The watchman sees it, reports how many rounds he has made, and leaves.</p>
<p>The program only checks whether there were at least 3. Why not precisely 5? Because time in a computer is never entirely exact. If it happens to be busy, then one stroke comes a bit later. A test that expects precisely 5 fails on one evening in a hundred, and nobody knows why.</p>
<h3>One close and everybody hears it</h3>
<p>If you want to tell ten watchmen to go home, then with a normal message you would have to send ten. And you would have to know how many there are. <code>close(done)</code> is different. From a closed channel everybody can receive at once, as often as they like. It is the light in the hall that goes on. Everybody sees it, whether there are three or three thousand.</p>
<p>This is why the type is <code>chan struct{{}}</code>, a channel for nothing. Nobody sends anything. It is only about it being closed.</p>
<h3>Turning off the clock</h3>
<p><code>defer t.Stop()</code> stands right behind it. In the past a ticker that had been forgotten went on ticking until the end of the program. Since Go 1.23 it is cleared away when nobody knows it any longer. The line is good manners nevertheless. It says to the reader that this clock has an end.</p>
<p>And if a round takes longer than the interval? Then strokes are left out. There is room for just one waiting stroke. Nobody has to make up for ten missed rounds one after the other. For checking, clearing up and reporting this is what you want.</p>
<h3>What the watchman needs in order to leave</h3>
<p>Look at the end of the loop. In the case for done there is a <code>return</code> and not a <code>break</code>. With break, the watchman would leave the select, go round in the loop once more, find done still closed, and so on, without end and with a hot processor. You have just read about this trap.</p>
<p>Before he leaves, he reports the number of rounds, <code>beats &lt;- n</code>. main waits for it. This has a pleasant side effect. When main goes on, it knows for certain that the watchman has really stopped. With <code>close(done)</code> alone one only knows that he has been told. Between &ldquo;told&rdquo; and &ldquo;gone&rdquo; there may be a moment in which he is still writing something. When shutting down a server this distinction decides whether the last order is still saved.</p>
''', kw=['ticker', 'time.NewTicker', 'quit channel', 'done channel', 'close to broadcast', 'periodic job'])

K.lesson('nilcase', 'Merging channels with the nil trick', f'''
<h3>Two queues at the airport</h3>
<p>Two planes have landed, and at the exit somebody is counting passengers from both doors. After a while door A closes. Now nobody else will come out of it. But the counter still looks there each time, and each time there is the answer, &ldquo;Nobody, closed.&rdquo; This goes so quickly that they do nothing else any longer.</p>
<p>You remember: from a closed channel one receives at once, a zero and a false. In a <code>select</code> it would therefore always be ready and would be chosen again and again. The program would run in circles at full speed, and the fan would start to hum.</p>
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
<h3>The trick with the nothing</h3>
<p>If a is closed, then the program sets <code>a = nil</code>. And a nil channel never answers. It is as if the door had been bricked up. select does not look there any more. Only b is left. When this is also closed, it becomes nil as well, and the loop is over, since its condition is <code>a != nil || b != nil</code>.</p>
<p>Three values come from a, 1, 2 and 3. Two come from b, 10 and 20. Together 5 values, sum 36. The order can be different each time. The sum cannot.</p>
<p>At first it looks like a trick, and it is one. But it is so common that everybody who reads Go recognises it at once. In the table of the last chapter it said, &ldquo;nil channel: blocks forever&rdquo;. Here you see what it is good for.</p>
<h3>Following it round by round</h3>
<p>Suppose that the values arrive like this: 1, 10, 2, 3, 20. After the first five rounds the sum is 36 and count is 5. Now both channels are empty. <code>send</code> for a calls close. In the next round the case for a answers with 0 and false. ok is false, so a becomes nil and <code>continue</code> jumps back up. The 0 is not added and not counted, this is important.</p>
<p>The condition: a is nil, b is not, so go on. Now only b can answer. It is closed as well, 0 and false, b becomes nil. The condition: both nil, so finished. Seven rounds for five values.</p>
<p>If somebody had forgotten the <code>ok</code>, what would happen? The sum would still be right, since only zeros are added. But count would rise by millions, and the loop would never end. Mistakes that only show in one of two numbers are the ones over which one sits the longest.</p>
''', kw=['nil channel', 'merge channels', 'fan in', 'disable select case'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Use select to wait on two channels.</p>',
        '<p>Timeouts with time.After, default for non blocking work, tickers.</p>',
        '<p>Quit channels, close to broadcast, the nil channel trick, fairness by random choice.</p>',
        '<p>Timer internals and the Go 1.23 timer changes, select cost with many cases, and reflect.Select for a dynamic number of channels.</p>')}
{grow('Wait on many channels.', 'Add timeouts and stops.', 'Build robust event loops.')}
<h3>Priorities, if you do need them</h3>
<p>Sometimes one thing really is more important than another. The fire alarm is more important than the telephone. But select throws dice. One helps oneself with two in a row. First a select with only the important channel and a <code>default</code>. If there is something, it is dealt with. If not, it goes on immediately to the second select, which waits for both.</p>
<p>It is not perfect. If both come in the tiny gap in between, then it is decided by dice after all. For stopping a program this does not matter, since on the next round at the latest it will be noticed. If you need a strict order, then you need a different structure, for instance a list protected by a lock from which one always takes the most important.</p>
<h3>A second example: the lock keeper on the Göta canal</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Birgitta Nyström operates a lock on the Göta canal. In her little house there is a radio over which boats announce themselves, a bell on the quay for those without a radio, and a telephone to the head office. In summer something happens every few minutes.</p>
<p>In her first week she thought she had to work through a list. First radio, then bell, then telephone, then from the front again. She stood at the radio for ten minutes and listened to it hissing, while on the quay a Dutchman rang the bell until his arm hurt. Her predecessor laughed. &ldquo;Sit down. Drink your coffee. You will hear it.&rdquo;</p>
<p>When the radio and the bell go at the same time, she takes whichever she happens to feel like. &ldquo;Is that fair?&rdquo; asks a trainee. &ldquo;Fairer than if I always took the radio,&rdquo; she says. &ldquo;They would have a better chance only because they have more money for equipment.&rdquo;</p>
<p>In spring head office says that a barge is coming. She gets everything ready. The barge does not come. An hour, two hours, a queue of sailing boats is forming. Now she sets the egg timer each time. &ldquo;If they are not here in twenty minutes, I will let the others through.&rdquo; The barge came at five in the evening. It had a broken engine and nobody had thought of her.</p>
<p>The waiting quay has places for four boats. When the fifth comes, it used to moor somehow, across the others, and in the end nobody could get in or out. Now there is a light. &ldquo;Full, please wait at the island.&rdquo; People grumble. But it runs.</p>
<p>Every half hour she reads the water level, notes it down and sits down again. If two rafts have wedged themselves in and she misses one, she does not read it twice afterwards. The water does not care about ten past two.</p>
<p>There are two canals that meet just before the lock. One of them is closed on 1 September. In her first autumn she went on looking over there every minute. &ldquo;Nothing. Nothing. Nothing.&rdquo; Then she pulled down the blind on that side. In the afternoon the trainee asks why it is so dark. &ldquo;Nothing comes from there until May.&rdquo;</p>
<p>On the last day of the season a call comes from head office, and at the same moment all the lights along the canal go out. All 58 lock keepers see it and lock up. Nobody had to phone 58 times.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The topmost case has priority.&rdquo; With <code>switch</code> it is like this, with <code>select</code> it is not. If two are ready, it is decided by chance. People write the most important at the top, test it, it works, since in the test only one is ever ready. On a busy day it then sometimes happens the other way round. If the order matters, you have to build it.</p>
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
<p>Observe yourself for an hour. For how many things are you waiting at the same time? A message, the washing machine, the doorbell, the kettle. For which of them do you have a limit, &ldquo;If by three o&rsquo;clock nothing has come, then&rdquo;? And is there one for which you have been waiting for a long time without a limit?</p>
<p>Then answer: what does select do if there is a <code>default</code> and nothing is ready? What if there is no default? And what does <code>select {{}}</code> do, with nothing in it at all? It waits for ever.</p>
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
