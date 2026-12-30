# Concurrency 3.1: concurrency patterns. Checked against the Go blog "Go Concurrency Patterns: Pipelines and
# cancellation" (fan out, fan in, bounded parallelism), Effective Go (a buffered channel as a semaphore), the
# golang.org/x/sync/errgroup docs (Group, WithContext, SetLimit) and the golang.org/x/time/rate docs (token bucket
# Limiter). Third party module code is shown as files, not run on this page.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gofile, task

chapter('go-patterns')
K = Kit()

K.lesson('pool', 'Worker pools', f'''
<h3>One queue and four counters</h3>
<p>In many banks there used to be one queue in front of each counter. One always stood in the wrong one. In front of you somebody was opening an account for their nephew, and next door the people were flying past. Today there is mostly one queue for all. Whoever is free calls the next one. Nobody is unlucky any longer, and no counter stands empty as long as somebody is waiting.</p>
<p>And there are four counters and not a thousand. If a thousand customers come, a thousand counters are not set up. The hall is not big enough for it.</p>
<p>In Go this is a worker pool. A channel is the queue, and a fixed number of goroutines are the counters.</p>
{viz('gopool')}
<h3>Calculating it along</h3>
<p>In the animation there are 8 jobs with 3, 1, 2, 4, 2, 1, 3 and 2 seconds, and 3 workers. Together this is 18 seconds. The first three jobs are given out straight away. The second worker is finished after 1 second and takes the fourth job, the long one. The third is finished after 2 and takes the fifth. At the end the last one is finished after 7 seconds.</p>
<p>18 divided by 7 is about 2.6. Not quite three times as fast, although there are three. At the end some stand there with nothing to do, while the last one is still working.</p>
<p>Now set it to 1 worker: 18 seconds. Then to 5. It gets better, but not five times as good. In the end the longest job is the limit. Nobody can be finished before a job that takes 4 seconds is finished.</p>
{gorun('pool', """
package main

import (
	"fmt"
	"sync"
)

type Job struct{ ID, Size int }
type Result struct{ ID, Pages int }

func worker(jobs <-chan Job, results chan<- Result, wg *sync.WaitGroup) {
	defer wg.Done()
	for j := range jobs {
		results <- Result{ID: j.ID, Pages: j.Size / 2}
	}
}

func main() {
	jobs := make(chan Job)
	results := make(chan Result, 10)
	var wg sync.WaitGroup
	for range 3 {
		wg.Add(1)
		go worker(jobs, results, &wg)
	}
	for i := 1; i <= 10; i++ {
		jobs <- Job{ID: i, Size: i * 10}
	}
	close(jobs)
	wg.Wait()
	close(results)

	total := 0
	for r := range results {
		total += r.Pages
	}
	fmt.Println("pages printed:", total)
}
""", {11: 'Each worker loops until the jobs channel is closed.',
      22: 'A fixed number of workers: 3.',
      27: 'Send all jobs. Free workers pick them up.',
      29: 'No more jobs: the workers range loops end.',
      30: 'Wait for the workers, then close results so the reading loop can end.'})}
<h3>Ten documents for three printers</h3>
<p>Ten jobs of the sizes 10, 20 and so on up to 100 pages. Each printer prints on both sides, so it halves the number. 5 + 10 + 15 up to 50, together 275. In the output it says <code>pages printed: 275</code>.</p>
<p>Look at how it ends, because this is the part that one gets wrong. main has sent all ten and closes <code>jobs</code>. The three workers empty the queue, their <code>range</code> ends, each one calls Done. main has waited for this and now closes <code>results</code>. Then it reads them.</p>
<p>Why does <code>results</code> have ten places? Because main only starts reading when all of them have finished. If there were no places, then the first worker would stand there with its result and never get rid of it, main would wait for the worker, and that would be the end. With more jobs than one would like to reserve places for, one puts the waiting and closing into a goroutine of its own and reads at the same time. You will see this in the next section.</p>
<h3>How many workers</h3>
<p>If they calculate, as many as there are cores. If they wait for something, more, and how many the other side decides. If the database permits 20 connections, then 50 workers bring nothing. 30 of them are standing in front of a door. Begin with a small number, measure, double it, measure again. As soon as it no longer gets faster, go one step back.</p>
<h3>Following three workers</h3>
<p>Take the animation with 8 jobs and write down who is doing what. Worker 1: job 1 from 0 to 3, job 6 from 3 to 4, job 7 from 4 to 7. Worker 2: job 2 from 0 to 1, job 4 from 1 to 5. Worker 3: job 3 from 0 to 2, job 5 from 2 to 4, job 8 from 4 to 6.</p>
<p>Worker 1 has worked for 7 seconds, worker 2 for 5, worker 3 for 6. Together 18, and it is right. Now imagine that one had divided it up beforehand, jobs 1, 4 and 7 for the first, 2, 5 and 8 for the second, 3 and 6 for the third. The first would have needed 3 + 4 + 3, so 10 seconds, the third only 3. The shared queue saves these 3 seconds, and nobody had to know beforehand how long each job would take.</p>
''', kw=['worker pool', 'bounded concurrency', 'jobs channel', 'results channel'])

K.lesson('fan', 'Fan out, fan in', f'''
<h3>Marking exams</h3>
<p>There are 90 exams to be marked. One teacher would need the whole weekend. Three colleagues each take a pile. This is fan out, one thing is spread over several. In the evening all of them bring their marks to the secretary, who enters them in one list. This is fan in, several things come together at one place.</p>
<p>The secretary does not go from room to room. She sits at her table, and whoever has something comes by. In which order it comes does not matter to her.</p>
{gorun('fanin', """
package main

import (
	"fmt"
	"sync"
)

func source(start, end int) <-chan int {
	out := make(chan int)
	go func(out chan<- int) {
		for i := start; i <= end; i++ {
			out <- i
		}
		close(out)
	}(out)
	return out
}

func merge(chans ...<-chan int) <-chan int {
	out := make(chan int)
	var wg sync.WaitGroup
	for _, c := range chans {
		wg.Add(1)
		go func(c <-chan int) {
			defer wg.Done()
			for v := range c {
				out <- v
			}
		}(c)
	}
	go func(wg *sync.WaitGroup) {
		wg.Wait()
		close(out)
	}(&wg)
	return out
}

func main() {
	sum, n := 0, 0
	for v := range merge(source(1, 10), source(11, 20), source(21, 30)) {
		sum += v
		n++
	}
	fmt.Println(n, "numbers, sum", sum)
}
""", {19: 'merge fans in any number of channels into one.',
      22: 'One goroutine per input copies values to out.',
      30: 'Close out only after every copier has finished.',
      39: 'Values arrive in mixed order, but the total is fixed.'})}
<h3>Three sources, one mouth</h3>
<p>Three sources serve numbers, 1 to 10, 11 to 20 and 21 to 30. <code>merge</code> puts one goroutine in front of each. It takes from its source and passes on to the shared channel. main sees only this one.</p>
<p>30 numbers, sum 465. You can check it: 30 times 31 divided by 2. The order is different each time, this one only sees if one prints them.</p>
<h3>Who turns off the light</h3>
<p>The shared channel has to be closed when everything has arrived. But which of the three closes it? The first one that is finished must not, the others are still at it. None of them knows whether it is the last.</p>
<p>So there is a fourth. It does nothing but wait for the three with a WaitGroup and then close. <code>wg.Wait()</code>, <code>close(out)</code>, in a goroutine of its own. In a goroutine of its own because <code>merge</code> has to come back immediately. Otherwise main could not read, the three would not get rid of anything, and all of them would wait for each other.</p>
<p>These two lines you will see in every Go program that brings something together. When they are missing, look very closely.</p>
<h3>If the order does matter</h3>
<p>Marks go into a list with names, there the order is of no importance. But with the pages of a book it is. If three people type three chapters, then chapter 2 must not stand at the front only because it was finished sooner.</p>
<p>The simplest solution: each job carries its number with it, and the result is put into the box with this number. You know this from the WaitGroup, <code>sizes[id] = ...</code>. In the end everything lies in the right order, no matter when it came. If this is not possible because there is too much of it, one collects at the exit what has come too early, and passes it on only when its turn has come. But first ask whether the order is really needed. Often it is only a habit, and sorting at the end is cheaper.</p>
''', kw=['fan out', 'fan in', 'merge channels', 'multiplexing'])

K.lesson('limit', 'Semaphores, errgroup and rate limits', f'''
<h3>Five trolleys</h3>
<p>At the airport there are trolleys. If all of them are gone, one waits until somebody brings one back. Nobody has to count the people. The number of trolleys takes care of it.</p>
<p>A channel with three places can be used like this. <code>sem &lt;- struct{{}}{{}}</code> puts something in, so takes a place. If all three are taken, one waits. <code>&lt;-sem</code> makes it free again. This is called a semaphore.</p>
{gorun('semaphore', """
package main

import (
	"fmt"
	"sync"
	"sync/atomic"
)

var running, peak atomic.Int64

func call(id int, sem chan struct{}, wg *sync.WaitGroup) {
	defer wg.Done()
	sem <- struct{}{}
	defer func() { <-sem }()
	now := running.Add(1)
	for {
		p := peak.Load()
		if now <= p || peak.CompareAndSwap(p, now) {
			break
		}
	}
	running.Add(-1)
}

func main() {
	sem := make(chan struct{}, 3)
	var wg sync.WaitGroup
	for i := range 20 {
		wg.Add(1)
		go call(i, sem, &wg)
	}
	wg.Wait()
	fmt.Println("never more than 3 at once:", peak.Load() <= 3)
}
""", {13: 'Take a token. With 3 tokens out, the next goroutine waits here.',
      14: 'Give the token back when done.',
      15: 'Count how many are inside right now.',
      18: 'Remember the highest count seen, using CompareAndSwap.',
      25: 'Capacity 3 means at most 3 inside at once.'})}
<h3>Twenty want in, three may</h3>
<p>20 goroutines are started, and all of them want to go in at the same time. The program counts how many are inside, and remembers the highest number. It was never more than 3. <code>true</code>.</p>
<p>The loop with <code>CompareAndSwap</code> is the auction from the last chapter but one. &ldquo;If the highest is still 2, make it 3.&rdquo; If somebody was quicker, one looks again.</p>
<p>The difference from the pool: here for each task there is a goroutine, 20 altogether, only that most of them stand in front of the door. In the pool there are three, and they fetch the work. With 20 it does not matter. With ten million tasks you would have ten million standing in front of the door, at 2 kilobytes each. So then take the pool.</p>
{gofile('errgroup.go', """
package main

import (
	"context"
	"fmt"
	"net/http"

	"golang.org/x/sync/errgroup"
)

func main() {
	urls := []string{"https://go.dev", "https://pkg.go.dev", "https://example.com"}
	g, ctx := errgroup.WithContext(context.Background())
	g.SetLimit(2)
	for _, u := range urls {
		g.Go(func() error {
			req, err := http.NewRequestWithContext(ctx, http.MethodGet, u, nil)
			if err != nil {
				return err
			}
			resp, err := http.DefaultClient.Do(req)
			if err != nil {
				return fmt.Errorf("%s: %w", u, err)
			}
			resp.Body.Close()
			return nil
		})
	}
	if err := g.Wait(); err != nil {
		fmt.Println("first error:", err)
	}
}
""", {8: 'go get golang.org/x/sync to add it to go.mod.',
      13: 'ctx is cancelled as soon as any goroutine returns an error.',
      14: 'At most 2 requests at the same time.',
      16: 'g.Go is like go, but the function returns an error.',
      29: 'Wait returns the first error, after every goroutine has ended.'}, title='errgroup.go (needs golang.org/x/sync and the internet)')}
<h3>When something goes wrong</h3>
<p>The second program fetches three web pages, at most two at the same time. <code>errgroup</code> does three things that you would otherwise have to build yourself. It waits for all. It keeps the first error. And it cancels the others as soon as one fails, through the context that you get back along with it.</p>
<p>This is what one wants nearly always. If you need all four parts for a page and the second one fails, then the other three are worthless. Why should they go on? For real programs this is the first choice, even before the WaitGroup.</p>
{note('To limit requests per second rather than at once, use golang.org/x/time/rate: a token bucket Limiter with Wait(ctx).', 'tip')}
<h3>So many per second</h3>
<p>The semaphore limits how many are inside at the same time. Sometimes something else is demanded: &ldquo;at most 10 requests per second&rdquo;. If each one takes only 5 milliseconds, then with three trolleys 600 per second would still get through.</p>
<p>For this there is a bucket into which a coin falls every tenth of a second. Whoever wants in takes out a coin. If the bucket is empty, one waits for the next. If nothing was going on for some time, then a few coins have collected, and a small rush can go through at once. In Go this is the package <code>golang.org/x/time/rate</code>. Do not write it yourself.</p>
<h3>Which of the three limits</h3>
<p>A number at the same time: semaphore, pool or <code>SetLimit</code>. You are protecting something that takes up a place, such as connections, memory, open files.</p>
<p>A number per second: the bucket with the coins. You are keeping to a rule that somebody else has made, &ldquo;100 requests per minute, otherwise you will be blocked&rdquo;.</p>
<p>A number altogether: a simple counter. You are protecting money. If each request costs a cent, then it should be over after 5,000, no matter how slowly they come.</p>
<p>In a program that calls a paid service one needs all three. And decide what happens when the limit has been reached. Wait, turn away or report. &ldquo;Wait&rdquo; is right for a job at night. For a person in front of a screen, &ldquo;turn away with a clear sentence&rdquo; is nearly always better.</p>
''', kw=['semaphore', 'buffered channel semaphore', 'errgroup', 'SetLimit', 'rate limiting', 'token bucket'])

K.lesson('pitfalls', 'Common mistakes', f'''
<h3>The checklist in the cockpit</h3>
<p>Pilots with 20,000 hours read from a card before each start. Flaps, fuel, doors. Not because they are forgetful. Because each line on it was once forgotten by somebody who was sure that they would never forget it.</p>
{table(['Mistake', 'What happens', 'Fix'], [
    ['Sender outlives its reader', 'Goroutine leak', 'Buffered channel of the right size, or select with ctx.Done()'],
    ['Range over a channel nobody closes', 'Loop waits forever, deadlock', 'The sender closes when done'],
    ['wg.Add inside the goroutine', 'Wait may return too early', 'Add before go, or use wg.Go'],
    ['Unlimited goroutines for huge inputs', 'Memory and file handles run out', 'Worker pool or semaphore'],
    ['Shared variable without sync', 'Data race, random results', 'Mutex, atomic, or channel ownership'],
    ['time.Sleep to wait for goroutines', 'Flaky, slow', 'WaitGroup, channels, or testing/synctest in tests']])}
<h3>Going through the card</h3>
<p>The sender outlives its reader: somebody asks three servers, takes the first answer, and leaves. Two stand there with their answer in their hand, for ever. Give them a place to put it down, or give them a context.</p>
<p>Range over something that nobody closes: at the end everything stands still, and you do not see any error, because it is &ldquo;still running&rdquo;. Ask with each <code>range</code> over a channel: who closes it, and when?</p>
<p>Add inside the goroutine: goes well a hundred times. Take <code>wg.Go</code> and you never have to think about it again.</p>
<p>Unlimited goroutines: &ldquo;for each line in the file one goroutine&rdquo;. In the test the file has 40 lines. In real life it has 4 million, and each one opens a connection. The operating system permits 1,024 of them. From the 1,025th on it says &ldquo;too many open files&rdquo;.</p>
<p>Shared without an agreement: switch on the detector, always, in every test.</p>
<p>Sleep instead of waiting: on your fast computer 100 milliseconds are enough. On the test server, which is doing four other things, they are not. The test fails each Thursday, and at some point people stop looking at it.</p>
<h3>One question before every go</h3>
<p>Dave Cheney, who has taught many people Go, put it like this: never start a goroutine without knowing how it will stop. If you can answer in one sentence, &ldquo;it ends when the channel is closed&rdquo; or &ldquo;when the context is over&rdquo;, then write it. If you have to think about it, then do not write it yet.</p>
<h3>An error that hides</h3>
<p>Two of the mistakes in the table are related and produce something particularly confusing. A worker runs into a panic. With this the whole program goes down, not only this one goroutine. And a <code>recover</code> in main does not help, since it only catches what falls in its own goroutine.</p>
<p>So if a worker does something with foreign data that might go wrong, then it needs a <code>defer</code> with a recover of its own, that turns the panic into an error and reports it. In a web server the package <code>net/http</code> does this for each request. But if you start a goroutine in there yourself, then nobody is holding a net under it. One wrong index in a function that only sends statistics, and the whole shop is gone. <code>errgroup</code> helps here in newer versions, as it passes a panic on to the one who is waiting.</p>
''', kw=['goroutine leak', 'common mistakes', 'concurrency bugs', 'review checklist'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Build a worker pool with jobs and results channels.</p>',
        '<p>Fan out and fan in, semaphores, closing in the right place.</p>',
        '<p>errgroup with cancellation and limits, rate limiting, leak free designs.</p>',
        '<p>Back pressure, load shedding, and measuring the best number of workers with benchmarks and profiles.</p>')}
{grow('Use a worker pool.', 'Combine patterns.', 'Tune for load.')}
<h3>Which pattern for what</h3>
<p>Take three real tasks. You have a folder with 10,000 pictures that are to be made smaller. Calculating, a lot of it, all of the same kind. A pool, as many workers as cores.</p>
<p>You are building a start page that needs five pieces of information from five services. Few, different, one needs all of them. An errgroup with a context and a time limit.</p>
<p>You are reading measurements from twelve sensors and want to write them all into one file. Twelve sources, one place. Fan in, and only one goroutine writes. Then you do not even need a lock for the file.</p>
<p>Notice that nobody asked, &ldquo;Which pattern is the most modern?&rdquo; First comes the question of what there is a lot of, and what there is little of. Much work and few cores. Many sources and one file. The pattern is the answer to it.</p>
<h3>A second example: the laundry in Valparaíso</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Doña Carmen has a laundry in Valparaíso, with three machines. In the beginning she had a rule that each hotel has its own machine. The Hotel Reina had machine 1, and it ran from six in the morning until ten at night. The small pension had machine 3, and it ran for one hour. &ldquo;I have three machines, and one works,&rdquo; she said. Since she has put up one big basket for everybody and takes the next bundle when a machine is free, all three are finished at five.</p>
<p>Her nephew has an idea. &ldquo;Why do we not take everything at once?&rdquo; He fetches the washing from eleven hotels on one day. There are bundles on the stairs, in the kitchen, and in the car. The machines do not run any faster. But nobody can find anything any more, and in the evening one hotel gets the bath towels of another.</p>
<p>In the ironing room there are four women. Each one irons what is lying there. At the end all of it goes to one table, where Señor Ojeda packs. He does not go round and collect it. He sits there and says, &ldquo;Put it here.&rdquo; On the first day he had packed when the first woman said that she had finished. Two were still ironing. The Hotel Reina got 40 pillow cases instead of 60. Now there are four pegs on a line. Whoever goes home takes theirs off. When the line is empty, he closes the boxes.</p>
<p>There is hot water for two washes at the same time. If a third machine starts, all of them wash cold. Beside the boiler there hang two wooden spoons. Whoever starts a wash at 60 degrees takes one with them and hangs it back afterwards. Nobody has to know what the others are doing. If no spoon is hanging there, one waits.</p>
<p>One afternoon red wine gets into the drum with the wedding tablecloths. The first wash is ruined. The other two with tablecloths of the same wedding are still running. &ldquo;Shall I let them go on?&rdquo; asks the nephew. &ldquo;What for?&rdquo; says Carmen. &ldquo;The bride wants all of them white or none at all.&rdquo; She turns both off, rings the hotel, and starts again an hour earlier than if she had waited.</p>
<p>One evening she finds a girl in the yard, sitting beside a basket. She had been told, &ldquo;Wait here until somebody fetches it.&rdquo; That was at one. The guest had left at noon and had no longer needed his shirt. Nobody had thought of her. &ldquo;From now on,&rdquo; says Carmen, &ldquo;nobody is sent anywhere without being told until when.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;A pool is always better than one goroutine per task.&rdquo; Many people build one from habit, because in other languages threads are expensive. In Go starting one costs almost nothing. If there are 50 tasks and nothing scarce is involved, then simply start 50. A pool is needed when something is limited: the memory, connections, the patience of a foreign server. If you cannot say what you are protecting, you do not need it.</p>
{task('pool2', 'm', 'Square with a pool', '<p>Use 2 workers to square the numbers 1 to 5 and print the sum of the squares, <code>55</code>.</p>', """
package main

import "fmt"

func main() {
	fmt.Println(0)
}
""", """
package main

import (
	"fmt"
	"sync"
)

func worker(jobs <-chan int, out chan<- int, wg *sync.WaitGroup) {
	defer wg.Done()
	for n := range jobs {
		out <- n * n
	}
}

func main() {
	jobs := make(chan int)
	out := make(chan int, 5)
	var wg sync.WaitGroup
	for range 2 {
		wg.Add(1)
		go worker(jobs, out, &wg)
	}
	for i := 1; i <= 5; i++ {
		jobs <- i
	}
	close(jobs)
	wg.Wait()
	close(out)
	sum := 0
	for v := range out {
		sum += v
	}
	fmt.Println(sum)
}
""", '55\n', 'Copy the pool from the first lesson with 2 workers.')}
''', kw=['beginner', 'expert', 'pool of squares'])

K.lesson('recap', 'Chapter summary', f'''
<p>Watch a supermarket, a post office or a petrol station for ten minutes. One queue or several? How many counters, and what limits their number? What happens to somebody who has only one question? Would it be faster with one more, or is something else the bottleneck?</p>
<p>And calculate: 12 jobs of 1 second each, 4 workers. 3 seconds. And if one of the 12 takes 5 seconds? Then it is 5 at the least, no matter how many workers there are.</p>
{recap([
    '<b>Worker pool</b>: a jobs channel, K workers, a results channel, close jobs, Wait, close results.',
    '<b>Fan out, fan in</b>: many readers share work, merge brings channels back into one.',
    '<b>Limits</b>: a buffered channel semaphore, errgroup with SetLimit, x/time/rate for per second limits.',
    '<b>errgroup</b> returns the first error and cancels the rest through its context.',
    '<b>Avoid</b> leaks, double close, missing close, unbounded goroutines and sleeps.'],
    'Concurrency 3.2: the memory model and leaks.')}
''', kw=['summary'])

K.quiz('e', 'Why use a worker pool?', ['To use more memory', 'To cap how many jobs run at once', 'To avoid channels', 'To sort jobs'], 1, 'Bounded.', 'A fixed number of workers protects resources.')
K.quiz('e', 'What does fan in do?', ['Splits work', 'Merges several channels into one', 'Closes channels', 'Sorts values'], 1, 'Many to one.', 'merge(...)')
K.quiz('e', 'How do workers know there are no more jobs?', ['A timer', 'The jobs channel is closed, so range ends', 'They count', 'A panic'], 1, 'close(jobs).', 'range stops on close.')
K.quiz('e', 'A buffered channel used to limit concurrency is called?', ['A mutex', 'A semaphore', 'A ticker', 'A pool'], 1, 'Tokens.', 'Capacity = how many at once.')
K.quiz('m', 'When should results be closed in the pool?', ['Before the workers start', 'After wg.Wait() returns', 'Inside each worker', 'Never'], 1, 'After all writers finish.', 'Closing early would panic a worker.')
K.quiz('m', 'What does errgroup.WithContext give you?', ['Only a WaitGroup', 'A group and a ctx cancelled when any goroutine fails', 'A pool of threads', 'A channel'], 1, 'Cancel on first error.', 'g.Wait returns that error.')
K.quiz('m', 'What does g.SetLimit(2) do?', ['Two errors max', 'At most 2 goroutines of the group run at once', 'Two retries', 'Two second timeout'], 1, 'Bounded.', 'g.Go blocks while 2 are running.')
K.quiz('m', 'Which package limits requests per second?', ['sync', 'golang.org/x/time/rate', 'time/limit', 'net/limit'], 1, 'Token bucket.', 'rate.NewLimiter.')
K.quiz('h', 'A goroutine sends its answer on an unbuffered channel, but the caller already timed out. What happens?', ['Nothing', 'The goroutine blocks forever: a leak', 'Panic', 'The value is dropped'], 1, 'Nobody receives.', 'Use a buffer of 1 or select on ctx.Done().')
K.quiz('h', 'Why should wg.Add not be inside the goroutine?', ['Style', 'Wait may run before Add and return early', 'It panics', 'It is slower'], 1, 'Ordering.', 'Add before go.')
K.quiz('x', 'Interview: how do you choose the number of workers?', ['Always 10', 'CPU bound: about the number of cores. I/O bound: more, found by measuring', 'One per job', 'Always 1'], 1, 'Measure.', 'Benchmarks and profiles decide.')

K.calc('e', '10 jobs with sizes 10 to 100, pages = size / 2. Total pages?', '275', 'Half of 550.', ['10 + 20 + ... + 100 = 550.', '550 / 2.', eq('275')], check=275)
K.calc('e', 'merge of 1 to 10, 11 to 20 and 21 to 30. Sum?', '465', '1 to 30.', ['30 &times; 31 / 2.', '= 465.', eq('465')], check=465)
K.calc('m', '8 jobs of 3, 1, 2, 4, 2, 1, 3, 2 seconds with 1 worker. Total time?', '18', 'Add all.', ['3 + 1 + 2 + 4 = 10.', '2 + 1 + 3 + 2 = 8.', eq('18 s')], check=18)
K.calc('m', 'Same jobs with 3 workers (first free worker takes the next job). Finish time?', '7', 'Simulate.', ['w1 J1 0 to 3, w2 J2 0 to 1, w3 J3 0 to 2.', 'w2 J4 1 to 5, w3 J5 2 to 4, w1 J6 3 to 4, w1 J7 4 to 7, w3 J8 4 to 6.', eq('last ends at 7 s')], check=7)
K.calc('h', 'Semaphore of 3, 20 calls of 30 ms each. Minimum total time?', '210', 'Batches of 3.', ['20 / 3 rounds up to 7 rounds.', '7 &times; 30 ms.', eq('210 ms')], check=210)
K.calc('h', 'A rate limiter allows 5 per second. How many seconds for 60 requests?', '12', 'Divide.', ['60 / 5.', 'Ignoring the starting burst.', eq('12 s')], check=12)

K.must('Worker pool', 'jobs chan, K workers ranging over it, results chan. close(jobs), wg.Wait(), close(results).')
K.must('Fan out and in', 'Several readers on one channel. merge copies many channels into one, closing after all copiers end.')
K.must('Limits', 'Buffered channel semaphore. errgroup.SetLimit. x/time/rate for rate.')
K.must('errgroup', 'g, ctx := errgroup.WithContext(ctx). g.Go(func() error). g.Wait() gives the first error.')
K.must('Leaks', 'Every send needs a receiver or a buffer or a ctx.Done escape. Close from the sender after all sends.')

T = K.topic(
    slug='go-patterns', topic='go-patterns', step=(3, 'Patterns and the memory model', 'go-c3', 'Worker pools, fan in, limits, the memory model and leaks.', 'Advanced'),
    title='Concurrency patterns', short='Patterns', badge='3.1', minutes=50,
    lead='Use the proven shapes of concurrent Go: worker pools, fan out and fan in, semaphores, errgroup and rate limits, and the mistakes to avoid.',
    desc='Go concurrency patterns, worker pool, fan out, fan in, merge channels, semaphore, buffered channel, errgroup, SetLimit, WithContext, rate limiting, token bucket, goroutine leak, common mistakes',
    summary='Worker pools, fan out and fan in, semaphores, errgroup and rate limits.',
    keywords=['worker pool', 'fan in', 'semaphore', 'errgroup', 'rate limit'],
    recap='<p>Most concurrent Go programs are built from a few patterns: pools, fan in and out, and limits. Use them and close channels in the right place.</p>',
    added='2026-12-03')
