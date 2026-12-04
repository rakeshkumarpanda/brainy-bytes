# Under the hood 3.1: interviews and careers. Checked against go.dev/solutions (case studies from Google, Uber,
# Cloudflare, PayPal, American Express and Dropbox), the project pages of Docker, Kubernetes, Terraform, Prometheus,
# Grafana, etcd, Hugo and CockroachDB (all written mainly in Go), the Go 1.22 release notes (per iteration loop
# variables), the Go FAQ (nil interface values), and the Go spec (defer order, append and shared backing arrays,
# writing to a nil map panics). Programs run with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh, see

chapter('go-careers')
K = Kit()

K.lesson('where', 'Where Go is used', f'''
{talk('Go was created at Google to build large, reliable network services with big teams. Today the software that runs the cloud is full of it. When you deploy an app with Docker, schedule it on Kubernetes, describe servers with Terraform and watch them with Prometheus and Grafana, you are using Go programs. Companies such as Google, Uber, Cloudflare, PayPal, American Express and Dropbox have published how they use Go on the official Go website. That is why Go skills show up in backend, cloud, platform and reliability job listings.')}
{viz('gocareer')}
{table(['Famous project in Go', 'What it does'], [
    ['Docker', 'Builds and runs containers'],
    ['Kubernetes', 'Runs containers across many machines'],
    ['Terraform', 'Creates cloud infrastructure from code'],
    ['Prometheus', 'Collects metrics and alerts'],
    ['Grafana (backend)', 'Dashboards for metrics and logs'],
    ['etcd', 'Reliable key value store used by Kubernetes'],
    ['Hugo', 'Very fast static website generator'],
    ['CockroachDB', 'Distributed SQL database']])}
''', kw=['Go jobs', 'careers', 'cloud native', 'Docker', 'Kubernetes', 'companies using Go'])

K.lesson('gotchas', 'Classic interview questions with code', f'''
{talk('Go interviews often include short programs where you predict the output. They test whether you really understand slices, maps, defer and interfaces. Read each program, guess the output, then step through it line by line to check. Each one maps to a chapter of this subject, so you know where to revise.')}
{gorun('gotchas', """
package main

import "fmt"

type MyErr struct{}

func (*MyErr) Error() string { return "my error" }

func find(fail bool) error {
	var p *MyErr
	if fail {
		p = &MyErr{}
	}
	return p
}

func main() {
	for i := 0; i < 3; i++ {
		defer fmt.Print(i, " ")
	}

	a := []int{1, 2, 3, 4}
	b := a[:2]
	b = append(b, 99)
	fmt.Println("a:", a)

	var m map[string]int
	fmt.Println("read nil map:", m["x"])
	func() {
		defer func() { fmt.Println("recovered:", recover()) }()
		m["x"] = 1
	}()

	err := find(false)
	fmt.Println("err == nil:", err == nil)
}
""", {10: 'A typed nil pointer.',
      14: 'Returned as an error interface, it carries a type, so it is not nil.',
      19: 'Defers run last in, first out, at the end of main.',
      23: 'b shares the backing array of a.',
      24: 'Capacity remains, so append writes into a[2].',
      28: 'Reading a nil map is fine and gives zero.',
      31: 'Writing to a nil map panics.',
      35: 'The famous nil interface trap: false.'}, title='Predict the output, then step through it')}
{table(['Question', 'Answer', 'Revise'], [
    ['Order of three defers', 'Reverse order: 2 1 0', 'Functions'],
    ['append to a sub slice', 'Can overwrite the original array', 'Slices'],
    ['Write to a nil map', 'Panic: assignment to entry in nil map', 'Maps'],
    ['Typed nil in an interface', 'Not equal to nil', 'Interfaces and errors'],
    ['Loop variable in goroutines', 'Since Go 1.22 each iteration has its own variable', 'Goroutines']])}
''', kw=['interview questions', 'defer order', 'slice aliasing', 'nil map', 'nil interface', 'predict the output'])

K.lesson('coding', 'Coding rounds and system design', f'''
{talk('Coding rounds for Go roles usually mix classic problems with concurrency. Be ready to write a worker pool, a rate limiter, a thread safe cache, or code that fans work out and collects results with a timeout. In system design rounds, explain how a Go service would handle load: goroutines per request, connection pools, timeouts and context, graceful shutdown, metrics and profiling. Practise by building small real projects, not only by solving puzzles.')}
{gorun('limiter', """
package main

import (
	"fmt"
	"time"
)

type Limiter struct {
	tokens chan struct{}
}

func NewLimiter(burst int, every time.Duration) *Limiter {
	l := &Limiter{tokens: make(chan struct{}, burst)}
	for range burst {
		l.tokens <- struct{}{}
	}
	go func() {
		t := time.NewTicker(every)
		defer t.Stop()
		for range t.C {
			select {
			case l.tokens <- struct{}{}:
			default:
			}
		}
	}()
	return l
}

func (l *Limiter) Allow() bool {
	select {
	case <-l.tokens:
		return true
	default:
		return false
	}
}

func main() {
	l := NewLimiter(3, 50*time.Millisecond)
	for i := 1; i <= 5; i++ {
		fmt.Println("request", i, "allowed:", l.Allow())
	}
	time.Sleep(60 * time.Millisecond)
	fmt.Println("after a pause:", l.Allow())
}
""", {8: 'A token bucket built from a buffered channel.',
      13: 'Room for burst tokens.',
      14: 'Start full.',
      20: 'Add one token every period.',
      23: 'If the bucket is full, drop the token.',
      32: 'Take a token without waiting.',
      42: 'Three requests fit in the burst, the rest are refused.',
      45: 'One token came back after 50 ms.'}, title='A classic interview task: a token bucket rate limiter')}
{steps('Projects that impress', ['A REST or gRPC service with a database, tests, Docker and CI.', 'A CLI tool released with GoReleaser.', 'A concurrent web crawler with limits and context.', 'A Kubernetes operator or a Terraform provider.', 'A small key value store with a write ahead log.', 'A contribution to an open source Go project.'])}
''', kw=['coding interview', 'rate limiter', 'token bucket', 'system design', 'portfolio projects'])

K.lesson('path', 'Your learning path from here', f'''
{talk('You now have the whole map, from installing Go to running services in the cloud. Keep the habit of reading real code: the standard library itself is clear and well commented. Follow the Go blog and the release notes twice a year, since a new version arrives every February and August. Join the community through the Go Forum, the Gophers Slack and meetups such as GopherCon. And build things people use, because nothing teaches faster.')}
{table(['Resource', 'Why'], [
    ['go.dev/doc and Effective Go', 'Official guides and style'],
    ['go.dev/blog and the release notes', 'New features every February and August'],
    ['pkg.go.dev', 'Docs for every public module'],
    ['The standard library source', 'Real, readable production code'],
    ['Go Forum, Gophers Slack, GopherCon', 'Ask questions and meet people'],
    ['The Go Code Playground on this site', 'Try ideas in seconds']])}
''', kw=['learning path', 'resources', 'Go blog', 'release cycle', 'community'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Finish the Foundations and Data sections, write small programs.</p>',
        '<p>Build a tested REST service and a CLI, learn goroutines and context well.</p>',
        '<p>Ship services with Docker and Kubernetes, profile them, answer design questions.</p>',
        '<p>Lead Go teams, design platforms, contribute to Go or major Go projects.</p>')}
{grow('Learn the language.', 'Build real services.', 'Lead and contribute.')}
{task('defer', 'e', 'Fix the countdown', '<p>The program should print <code>3 2 1 go</code> on one line using three defers. Change the loop so the defers print in the right order.</p>', """
package main

import "fmt"

func main() {
	defer fmt.Println("go")
	for i := 3; i >= 1; i-- {
		defer fmt.Print(i, " ")
	}
}
""", """
package main

import "fmt"

func main() {
	defer fmt.Println("go")
	for i := 1; i <= 3; i++ {
		defer fmt.Print(i, " ")
	}
}
""", '3 2 1 go\n', 'Defers run in reverse, so register 1, 2, 3 to get 3, 2, 1. The first defer runs last.')}
''', kw=['beginner', 'expert', 'defer task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Go runs the cloud</b>: Docker, Kubernetes, Terraform, Prometheus, etcd and more.',
    '<b>Roles</b>: backend, cloud and platform, SRE, developer tools, data streaming.',
    '<b>Interview traps</b>: defer order, slice aliasing, nil maps, typed nil interfaces.',
    '<b>Coding rounds</b>: worker pools, rate limiters, caches, fan out with timeouts.',
    '<b>Keep growing</b>: release notes each February and August, real projects, open source.'],
    'You have finished the Go subject. Try the interview questions page next.')}
''', kw=['summary'])

K.quiz('e', 'Which of these is written in Go?', ['Linux kernel', 'Kubernetes', 'Photoshop', 'Excel'], 1, 'Kubernetes.', 'Also Docker and Terraform.')
K.quiz('e', 'Where was Go created?', ['Microsoft', 'Google', 'Apple', 'Meta'], 1, 'Google.', 'Announced in 2009.')
K.quiz('e', 'How often is a new Go version released?', ['Every month', 'Every six months (February and August)', 'Every 5 years', 'Never'], 1, 'Twice a year.', 'Read the release notes.')
K.quiz('e', 'Three defers print 0, 1, 2 when registered. Output order?', ['0 1 2', '2 1 0', 'Random', '1 2 0'], 1, 'LIFO.', 'Last in, first out.')
K.quiz('m', 'a := []int{1,2,3,4}, b := a[:2], b = append(b, 99). a?', ['[1 2 3 4]', '[1 2 99 4]', '[1 2 99]', 'Panic'], 1, 'Shared array.', 'Capacity allowed append in place.')
K.quiz('m', 'Reading m["x"] from a nil map?', ['Panic', '0', 'Error', 'nil'], 1, 'Zero value.', 'Writing panics.')
K.quiz('m', 'A nil *MyErr returned as error. err == nil?', ['true', 'false', 'Compile error', 'Panic'], 1, 'Typed nil.', 'Return a plain nil instead.')
K.quiz('m', 'A token bucket limiter with burst 3. Five instant requests allowed?', ['5', '3', '0', '1'], 1, 'Burst.', 'The rest are refused.')
K.quiz('h', 'Go 1.22 changed for loops how?', ['Removed them', 'Each iteration gets a new loop variable', 'Added while', 'Made them parallel'], 1, 'Per iteration.', 'Closures capture the right value.')
K.quiz('h', 'Best way to stand out for a Go backend role?', ['Only certificates', 'Real projects with tests, Docker, CI and clear READMEs', 'Long CV', 'Many languages'], 1, 'Proof of work.', 'Show running code.')
K.quiz('x', 'Interview: design a URL shortener in Go. What do you mention?', ['Only the handler', 'net/http handlers, a store with a pool, caching, rate limits, timeouts, graceful shutdown, metrics', 'A single global map', 'Nothing about load'], 1, 'Whole system.', 'Talk about failure modes too.')

K.calc('e', 'Defers registered for i = 0, 1, 2. First printed value?', '2', 'Last in, first out.', ['Registered 0, then 1, then 2.', '2 runs first.', eq('2')], check=2)
K.calc('e', 'Go releases twice a year. Releases in 5 years?', '10', '2 &times; 5.', ['February and August.', '5 years.', eq('10')], check=10)
K.calc('m', 'In the gotcha program, a = [1 2 3 4], b = a[:2], append 99. Value of a[2] after?', '99', 'Shared array.', ['len(b) = 2, cap(b) = 4.', 'append writes index 2.', eq('99')], check=99)
K.calc('m', 'Limiter burst 3, refill one every 50 ms. Tokens available 160 ms after using all 3 (bucket max 3)?', '3', 'Refills then cap.', ['Refills at 50, 100, 150 ms.', '3 tokens, which is the max.', eq('3')], check=3)
K.calc('h', 'A crawler fetches 600 pages, 200 ms each, with 20 workers. Seconds?', '6', 'Waves.', ['600 / 20 = 30 waves.', '30 &times; 0.2 s.', eq('6 s')], check=6)
K.calc('h', 'Same crawl with a limit of 50 requests per second. Seconds at least?', '12', 'Rate bound.', ['600 / 50.', 'The limit is slower than the workers.', eq('12 s')], check=12)

K.must('Where Go runs', 'Docker, Kubernetes, Terraform, Prometheus, Grafana, etcd, Hugo, CockroachDB. Cloud, backend, SRE, tools.')
K.must('Interview traps', 'Defer LIFO, slice aliasing with append, nil map write panics, typed nil interface is not nil, Go 1.22 loop variables.')
K.must('Coding rounds', 'Worker pool, token bucket limiter, thread safe cache, fan out with context timeout, graceful shutdown.')
K.must('Portfolio', 'A tested service with DB, Docker and CI. A released CLI. An open source contribution.')
K.must('Keep learning', 'go.dev docs and blog, release notes each February and August, pkg.go.dev, the standard library source.')

T = K.topic(
    slug='go-careers', topic='go-careers', step=(2, 'Writing great Go', 'go-p2', 'Design, security and careers.', 'Expert'),
    title='Interviews, careers and what next', short='Careers', badge='2.3', minutes=35,
    lead='See where Go is used and which roles need it, practise the classic predict the output interview questions, write a rate limiter like in coding rounds, and plan your next steps.',
    desc='Go careers jobs, companies using Go, Docker Kubernetes Terraform written in Go, Go interview questions defer order slice aliasing nil map nil interface, rate limiter token bucket, system design, portfolio projects, learning path',
    summary='Where Go is used, interview traps, coding rounds and next steps.',
    keywords=['Go interview', 'careers', 'rate limiter', 'portfolio', 'gotchas'],
    recap='<p>Go powers the cloud. Know the classic traps, practise concurrency tasks, and build real projects.</p>',
    added='2026-12-04')
