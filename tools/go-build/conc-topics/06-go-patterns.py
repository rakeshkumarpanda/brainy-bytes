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
{talk('Starting one goroutine per job is fine for a hundred jobs, but not for ten million images to resize, because each one uses memory, files or database connections. A worker pool fixes the number of workers. Jobs go into a channel, a fixed group of workers take jobs as they become free, and results come back on another channel. It is like a bank with four counters and one queue: whoever is free calls the next customer.')}
{viz('gopool')}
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
''', kw=['worker pool', 'bounded concurrency', 'jobs channel', 'results channel'])

K.lesson('fan', 'Fan out, fan in', f'''
{talk('Fan out means several goroutines read from the same channel to share the work. Fan in means merging several channels into one, so one reader sees everything. Together they let you split a big job across helpers and collect all the answers in one place, like several students each marking a stack of papers and handing the marks to one teacher.')}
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
''', kw=['fan out', 'fan in', 'merge channels', 'multiplexing'])

K.lesson('limit', 'Semaphores, errgroup and rate limits', f'''
{talk('Sometimes you want one goroutine per task but no more than, say, five running at once, so you do not overload a website you are calling. A buffered channel of size five works as a semaphore: put a token in before you start, take it out when you finish. For real projects, the errgroup package runs a group of goroutines, stops them all when one fails, returns the first error, and can limit how many run at once with SetLimit.')}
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
{note('To limit requests per second rather than at once, use golang.org/x/time/rate: a token bucket Limiter with Wait(ctx).', 'tip')}
''', kw=['semaphore', 'buffered channel semaphore', 'errgroup', 'SetLimit', 'rate limiting', 'token bucket'])

K.lesson('pitfalls', 'Common mistakes', f'''
{talk('Most concurrency bugs come from a small list of mistakes. A goroutine that sends on a channel nobody reads anymore leaks forever. Closing a channel from the receiver side, or twice, panics. Forgetting to close the results channel makes a range loop wait forever. And unbounded goroutines can eat all your memory. Keep this table close when you review concurrent code.')}
{table(['Mistake', 'What happens', 'Fix'], [
    ['Sender outlives its reader', 'Goroutine leak', 'Buffered channel of the right size, or select with ctx.Done()'],
    ['Range over a channel nobody closes', 'Loop waits forever, deadlock', 'The sender closes when done'],
    ['wg.Add inside the goroutine', 'Wait may return too early', 'Add before go, or use wg.Go'],
    ['Unlimited goroutines for huge inputs', 'Memory and file handles run out', 'Worker pool or semaphore'],
    ['Shared variable without sync', 'Data race, random results', 'Mutex, atomic, or channel ownership'],
    ['time.Sleep to wait for goroutines', 'Flaky, slow', 'WaitGroup, channels, or testing/synctest in tests']])}
''', kw=['goroutine leak', 'common mistakes', 'concurrency bugs', 'review checklist'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Build a worker pool with jobs and results channels.</p>',
        '<p>Fan out and fan in, semaphores, closing in the right place.</p>',
        '<p>errgroup with cancellation and limits, rate limiting, leak free designs.</p>',
        '<p>Back pressure, load shedding, and measuring the best number of workers with benchmarks and profiles.</p>')}
{grow('Use a worker pool.', 'Combine patterns.', 'Tune for load.')}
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
