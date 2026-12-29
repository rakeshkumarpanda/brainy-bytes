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
<h3>What lies under the road</h3>
<p>You walk along a street and see shops, cars, people. Under the road there are pipes for water, cables for electricity, lines for the internet. You only think of them when somebody has dug a hole. The people who work down there are never out of work.</p>
<p>Go is a language for what lies under the road. Hardly anybody will ever see that the thing they use was written in it. But when somebody packs an app into a container, distributes it over 100 machines and watches whether it is well, then Docker, Kubernetes, Prometheus and Grafana are at work, and all of these are written in Go.</p>
<p>This is where the jobs come from. Not as many as for Java or JavaScript. But there are also fewer people who can do it well, and the work often lies where a lot depends on it.</p>
{table(['Famous project in Go', 'What it does'], [
    ['Docker', 'Builds and runs containers'],
    ['Kubernetes', 'Runs containers across many machines'],
    ['Terraform', 'Creates cloud infrastructure from code'],
    ['Prometheus', 'Collects metrics and alerts'],
    ['Grafana (backend)', 'Dashboards for metrics and logs'],
    ['etcd', 'Reliable key value store used by Kubernetes'],
    ['Hugo', 'Very fast static website generator'],
    ['CockroachDB', 'Distributed SQL database']])}
<h3>Which way suits you</h3>
{viz('gocareer')}
<p>In the animation everybody starts with the same thing. First the language, then concurrency, then the standard library with testing. In this subject you have been through all of this. After that the ways part.</p>
<p>As a backend developer you build what is behind an app: HTTP, SQL, gRPC, tests, Docker. Switch to cloud and platform. There it is Kubernetes from the inside, operators, Terraform. In the list there are also the engineer who looks after reliability, with profiling and metrics, somebody who builds tools for developers, and somebody who moves large quantities of data.</p>
<p>Choose by what you enjoyed. Did you like the chapter with the taxis at the station? Then backend. Were you more interested in what happens when a container is stopped? Platform or reliability. Did you find the one about the penknife the best? Tools. You do not have to decide for life. The first three steps are the same, and people change over all the time.</p>
<h3>Reading an advertisement</h3>
<p>&ldquo;5 years of Go, Kubernetes, Kafka, gRPC, Terraform, AWS, PostgreSQL, Redis.&rdquo; Nobody can do all of this. It is a wish list which three people have put together. If you can do about half, and can show one thing that you have built, then write to them. What they really need stands mostly in the section about what one will do, and not in the list below.</p>
<h3>What the day looks like</h3>
<p>People imagine that one writes code for eight hours. Look at an ordinary Tuesday of a backend developer. A quarter of an hour of talking about who is doing what. An hour of reading: somebody else&rsquo;s pull request. Two hours of writing, of which half are tests. An hour of searching for why something was slow last night. Half an hour at the whiteboard. And in between a lot of small questions, &ldquo;Do you know where this is set?&rdquo;</p>
<p>So reading, searching and explaining together take more time than writing. You can practise all three already now. Read other people&rsquo;s code. Find a mistake in a program you have not written. And explain one chapter from this subject to somebody who knows nothing about it. If they nod at the end and can say it in their own words, then you have practised something that is asked for in every job.</p>
''', kw=['Go jobs', 'careers', 'cloud native', 'Docker', 'Kubernetes', 'companies using Go'])

K.lesson('gotchas', 'Classic interview questions with code', f'''
<h3>The questions from the driving test</h3>
<p>In the theory test for the driving licence there are pictures with a crossing, and three cars. Who drives first? The question does not come because this crossing exists. It comes because somebody who knows the rule can answer it, and somebody who only has a feeling cannot.</p>
<p>In interviews there are such pictures of a crossing in Go. They are always the same ones, and you know all of them already. Cover up the output and guess first.</p>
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
<h3>Going through the crossings</h3>
<p><code>a: [1 2 99 4]</code>. b is a window onto a, two wide. Behind it there is still room, in the array of a. So append writes the 99 right there, over the 3. Whoever says <code>[1 2 3 4]</code> has not understood that a slice is a window.</p>
<p><code>read nil map: 0</code>. Reading is allowed. Then writing: panic, and recover catches it.</p>
<p><code>err == nil: false</code>. The most famous one. <code>find</code> returns a <code>*MyErr</code> that is nil. But what is returned is an <code>error</code>, a box with two compartments, type and value. In the one for the type there is <code>*MyErr</code>. So the box is not empty. The advice: if all is well, write <code>return nil</code>, never an empty variable of your own type.</p>
<p><code>2 1 0</code>, at the very end, although it stands right at the top. defer runs when leaving, in reverse order.</p>
{table(['Question', 'Answer', 'Revise'], [
    ['Order of three defers', 'Reverse order: 2 1 0', 'Functions'],
    ['append to a sub slice', 'Can overwrite the original array', 'Slices'],
    ['Write to a nil map', 'Panic: assignment to entry in nil map', 'Maps'],
    ['Typed nil in an interface', 'Not equal to nil', 'Interfaces and errors'],
    ['Loop variable in goroutines', 'Since Go 1.22 each iteration has its own variable', 'Goroutines']])}
<h3>What the interviewer wants to hear</h3>
<p>Not the answer, or at least not only that. If you say, "99, since append writes into the same array as long as the capacity is enough. If I wanted to avoid that, I would write <code>a[:2:2]</code>," then you have shown three things. You know it, you know why, and you have had it happen in your own work.</p>
<p>And if you do not know? &ldquo;I am not sure. I think that defer runs in reverse, so 2 1 0. I would try it out.&rdquo; This is a good answer. Bad is to say something wrong with great certainty. In a team nobody wants to work with this person at three in the morning.</p>
<h3>Three more crossings</h3>
<p>Guess first. <code>for i := range 3 {{ go func() {{ fmt.Println(i) }}() }}</code>. Since Go 1.22 each round has its own i, so 0, 1 and 2 come, in some order. But if main ends straight afterwards, then perhaps nothing at all comes. Whoever says both has understood it.</p>
<p><code>s := "héllo"</code> and <code>len(s)</code>. 6, since é takes two bytes in UTF-8. <code>ch := make(chan int)</code> and then <code>ch &lt;- 1</code> in main, without anybody else. <code>all goroutines are asleep - deadlock!</code>, as nobody is there to take it.</p>
<p>Try all three in the playground on this site. An answer that one has seen oneself stays. One that one has only read has gone by the next morning.</p>
''', kw=['interview questions', 'defer order', 'slice aliasing', 'nil map', 'nil interface', 'predict the output'])

K.lesson('coding', 'Coding rounds and system design', f'''
<h3>The turnstile at the swimming pool</h3>
<p>In a swimming pool there is a bowl with wristbands at the entrance, three of them. Whoever comes takes one and goes in. If the bowl is empty, then one is told, &ldquo;Not now.&rdquo; Every few minutes somebody puts a new one in. More than three never fit.</p>
<p>This is called a token bucket, and it is one of the most popular tasks in interviews. &ldquo;Write something that allows a user three requests at once, and after that one every 50 milliseconds.&rdquo; It is short enough for half an hour, and one sees whether somebody can deal with channels.</p>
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
<h3>How it is built</h3>
<p>The bowl is a channel with room for three. <code>struct{{}}</code> is in it, a wristband that weighs nothing. At first it is filled. A goroutine puts one in every 50 milliseconds. If the bowl is full, then with <code>default</code> it does nothing, otherwise it would be waiting there for ever.</p>
<p><code>Allow</code> tries to take one out. If there is one, true. If not, <code>default</code>, false. Nobody waits.</p>
<p>Three times true, twice false. Then 60 milliseconds of pause, in which one was put back, and true again.</p>
<h3>What comes afterwards</h3>
<p>The task is solved, and now the actual conversation begins. &ldquo;When does the goroutine in there stop?&rdquo; Never. This is a leak. If you mention it yourself before somebody asks, then you have won. A context would solve it.</p>
<p>&ldquo;What if there are a million users?&rdquo; Then a million goroutines with a million clocks would run. It can be done without any: remember when somebody was there last and how many they had, and calculate the rest when they come back. This is what <code>golang.org/x/time/rate</code> does. &ldquo;What if there are ten servers?&rdquo; Then the bowl must stand in a common place, in Redis for instance.</p>
<p>You see where this is going. From a small program to a system. How one thinks further there is what the subject System Design on this site is for, and one of its chapters is about precisely this limiter.</p>
{steps('Projects that impress', ['A REST or gRPC service with a database, tests, Docker and CI.', 'A CLI tool released with GoReleaser.', 'A concurrent web crawler with limits and context.', 'A Kubernetes operator or a Terraform provider.', 'A small key value store with a write ahead log.', 'A contribution to an open source Go project.'])}
<h3>One finished thing</h3>
<p>Of the six projects take one, and make it completely finished. With tests, a README that begins with &ldquo;What is this and how do I start it&rdquo;, a tag and a release. A single thing that somebody can install in one minute says more than fourteen that were begun. Most people never get to look at it for longer than two minutes. So make the first two good.</p>
<h3>Talking while you write</h3>
<p>In a coding round there is somebody beside you who sees nothing but your silence. So say what you are doing. &ldquo;I am taking a channel as the bowl, since then I do not need a lock.&rdquo; &ldquo;I am writing the simple way first and will look at the edge cases afterwards.&rdquo; If you are on the wrong path, then they can give you a hint, and they like to do so. If you are silent, they cannot.</p>
<p>Before you begin, ask two questions. &ldquo;How many users should there be?&rdquo; &ldquo;What should happen if the limit is reached, refuse or wait?&rdquo; With the second one half of the task is decided. People who start typing straight away often build the wrong thing very quickly.</p>
<p>And at the end go through it once with a small example, out loud, line by line, as you have done in every chapter here with the output. Three out of five mistakes show themselves in this one minute, and it makes a good impression to find them yourself.</p>
''', kw=['coding interview', 'rate limiter', 'token bucket', 'system design', 'portfolio projects'])

K.lesson('path', 'Your learning path from here', f'''
<h3>Learning to play the violin</h3>
<p>Nobody learns the violin by reading a book about it. But nobody learns it either by only scratching away for themselves. One practises a little each day, listens to others who can do it better, and at some point one plays together with somebody.</p>
{table(['Resource', 'Why'], [
    ['go.dev/doc and Effective Go', 'Official guides and style'],
    ['go.dev/blog and the release notes', 'New features every February and August'],
    ['pkg.go.dev', 'Docs for every public module'],
    ['The standard library source', 'Real, readable production code'],
    ['Go Forum, Gophers Slack, GopherCon', 'Ask questions and meet people'],
    ['The Go Code Playground on this site', 'Try ideas in seconds']])}
<h3>The three parts</h3>
<p>Every day a little. 30 minutes each day bring more than one Saturday per month. Take a small thing and build it, a tool for yourself, something that annoys you.</p>
<p>Listening to others. The standard library lies on your computer, and it is some of the best Go code there is. Jump into it from your editor. Read <code>strings.Builder</code>, it is about 100 lines long, and you will understand all of it. Then <code>sync.Once</code>. Then <code>http.TimeoutHandler</code>. You will see that it is not written by magicians. It is simple code in which somebody has thought for a long time.</p>
<p>Playing together. Look for a project in which there are issues with the label &ldquo;good first issue&rdquo;. The first contribution may be a spelling mistake in the documentation. With it you learn how one makes a pull request, how a review feels, and that there are people sitting there who are pleased.</p>
<p>In February and in August a new version comes out. The release notes take twenty minutes. In this subject you have met things which only came with 1.22, 1.24 and 1.26. Many people who have used Go for ten years do not know them.</p>
<h3>When it does not go forward</h3>
<p>There will be a week in which nothing works. The project is stuck, the mistake makes no sense, and everybody else seems to be faster. This is not a sign that it is not for you. It is the week before you understand something.</p>
<p>Make the problem smaller. Take out everything that does not belong to it, until there are twenty lines left that still show the mistake. In half of the cases you find it while doing this. In the other half you now have something that you can show to somebody. In the Go Forum nobody answers &ldquo;my program does not work&rdquo;, and nearly everybody answers twenty lines with &ldquo;I expect 3 and get 4&rdquo;.</p>
<p>Write down what it was, one sentence, in a file. After a year there are 60 sentences in it, and it is the best book about Go that there is for you.</p>
''', kw=['learning path', 'resources', 'Go blog', 'release cycle', 'community'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Finish the Foundations and Data sections, write small programs.</p>',
        '<p>Build a tested REST service and a CLI, learn goroutines and context well.</p>',
        '<p>Ship services with Docker and Kubernetes, profile them, answer design questions.</p>',
        '<p>Lead Go teams, design platforms, contribute to Go or major Go projects.</p>')}
{grow('Learn the language.', 'Build real services.', 'Lead and contribute.')}
<h3>A plan for 12 weeks</h3>
<p>Say that you have one hour on weekdays, so 60 hours in twelve weeks. This is not much, and it is enough if you divide it up.</p>
<p>Weeks 1 to 3, 15 hours: go through the parts on data and on concurrency once more, this time without looking at the output beforehand. Weeks 4 to 8, 25 hours: one project. A REST service with a database, tests, a Dockerfile. Weeks 9 and 10, 10 hours: make it finished. README, a page where one can try it out, a graph from pprof. Weeks 11 and 12, 10 hours: practise. Each day one small task aloud, in front of a wall or a friend, and in between send off five applications.</p>
<p>The most frequent mistake is to spend all 60 hours on part one. It feels like progress, because one always understands something new. But nobody will ever ask you which chapters you have read. They ask, &ldquo;What have you built, and what was difficult about it?&rdquo;</p>
<h3>A second example: Ifeoma and Tomasz</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ifeoma and Tomasz know each other from an evening class in Gdańsk. Both want to change jobs. She works in a call centre, he drives a tram.</p>
<p>Tomasz learns thoroughly. After four months he has done three courses and has a notebook with 200 pages, with colours. He knows what GOMAXPROCS is. When somebody asks him what he has built, he says, &ldquo;I still want to do the course on Kubernetes first.&rdquo;</p>
<p>In Ifeoma&rsquo;s call centre each morning somebody types numbers from an email into a table. It takes 40 minutes, and once a week there is a mistake in it. In the third week she writes a small program for it. It is ugly. It breaks when an email has an empty line at the end. She repairs it. Then her colleague wants it on Windows. She learns how to do this. Then somebody asks which version they have. She learns this too. After three months 30 people are using it.</p>
<p>She puts it on GitHub, without the names of the customers, and writes at the top what it is for. Then she looks at another tool in Go that she uses herself. In the instructions there is a command that no longer works. She corrects it. After two days there is a &ldquo;Thanks!&rdquo; from someone in Brazil. She shows it to her mother.</p>
<p>In the interview she is shown the thing with the slice. &ldquo;I am not sure,&rdquo; she says. &ldquo;I think it overwrites the 3. This happened to me in my tool, half of the list was suddenly there twice. I searched for it for an entire evening.&rdquo; The two on the other side look at each other. One of them grins. &ldquo;Me too,&rdquo; he says.</p>
<p>Then they ask about the limiter. She does the thing with the channel. &ldquo;But the goroutine never stops,&rdquo; she says, before she sits down. &ldquo;I would have to do something about that.&rdquo; They talk about it for twenty minutes, and at the end it is no longer like an examination.</p>
<p>In the evening Tomasz rings up. &ldquo;What did they ask?&rdquo; She tells him. &ldquo;I would have known the thing with the slice,&rdquo; he says. &ldquo;I know,&rdquo; says Ifeoma. &ldquo;So what have you built?&rdquo; It is quiet for a moment. &ldquo;The tram timetable,&rdquo; he says slowly. &ldquo;The one that we get on paper. One could do something about that.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;I have to know everything before I apply.&rdquo; The people on the other side do not know everything either. They look things up all day. What they are looking for is somebody who begins, who notices when something is wrong, who says so, and who is a little better in half a year than today. You can show all of this with one single small program. And if one says no, then this is one no. It is not the answer to the question of whether you can do it.</p>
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
<p>Write three sentences on a slip of paper. What have I built, or what will I build by the end of next month? What was difficult about it, or what do I expect to be difficult? Which way out of the animation suits me, and why?</p>
<p>Say them out loud. If they sound like you, then you are ready for the first question in every interview. You have come a long way since <code>Hello, World</code>. The rest you will learn by doing it.</p>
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
