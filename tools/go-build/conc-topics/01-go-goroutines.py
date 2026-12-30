# Concurrency 1.1: goroutines. Checked against the Go specification (go statements), Effective Go (goroutines,
# concurrency is not parallelism), the runtime package docs (GOMAXPROCS, NumGoroutine, NumCPU), the sync package docs
# (WaitGroup, and WaitGroup.Go added in Go 1.25), the Go 1.25 release notes (container aware GOMAXPROCS) and the Go
# 1.14 release notes (asynchronous preemption). Scheduler details from runtime/proc.go (G, M and P, local run queues
# of 256, work stealing) and the Go blog posts on the scheduler.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-goroutines')
K = Kit()

K.lesson('what', 'Goroutines: many things at once', f'''
<h3>Sunday lunch</h3>
<p>Rice takes 30 minutes, the curry 20, the salad 10. If somebody cooks one after the other and stands next to each pot until it is finished, then lunch is ready after an hour. Nobody does this. One puts the rice on. While it is bubbling away by itself, one puts on the curry. And while both are cooking, one cuts the salad. After 30 minutes everything is on the table.</p>
<p>You have not worked any faster. You have only not waited.</p>
<p>Programs wait constantly. For the hard disk, for the network, for a database. A single request over the network takes 50 milliseconds. In this time a processor could do 100 million steps. Instead it is standing in front of a pot.</p>
<p>In Go you put the word <code>go</code> in front of a call, and it runs on its own, while you go on. This is a goroutine.</p>
{gorun('first', """
package main

import (
	"fmt"
	"time"
)

func cook(dish string, minutes int) {
	time.Sleep(time.Duration(minutes) * 10 * time.Millisecond)
	fmt.Println(dish, "is ready")
}

func main() {
	go cook("rice", 3)
	go cook("curry", 2)
	cook("salad", 1)
	time.Sleep(40 * time.Millisecond)
	fmt.Println("all served")
}
""", {14: 'go starts cook in a new goroutine and moves on at once.',
      16: 'This one runs in main itself. Salad (10 ms) is ready first even though it started last.',
      17: 'A crude wait so the others can finish. The next lesson shows the right way.',
      18: 'Everything took about 50 ms, not 60, because the dishes cooked at the same time.'})}
<h3>Who is ready when</h3>
<p>The rice is put on with <code>go</code>, the curry too. main does the salad itself. The output says: salad is ready, curry is ready, rice is ready. This is precisely the reverse of the order in which they were started, because the shortest was finished first.</p>
<p>Together it took about 50 thousandths of a second. The program waits 10 for the salad and then 40 more. If it had done one after the other, it would have been 60 for the cooking alone.</p>
<h3>The host goes home and turns off the light</h3>
<p>Look at the last wait of 40. It looks superfluous, and it is not. If main is finished, then everything is finished. Go does not ask whether there is still something on the stove. Take the line away, and you get &ldquo;salad is ready&rdquo;, &ldquo;all served&rdquo;, and the rice never appears.</p>
<p>This is the first surprise for everybody. They write <code>go doSomething()</code>, start the program, and see nothing. It is not broken. The host has gone home.</p>
{note('When main returns, the program ends, even if other goroutines are still running. They are not waited for.', 'warn')}
<h3>What is handed over with the start</h3>
<p><code>go cook("rice", 3)</code> first works out what is in the brackets and only then lets the goroutine go. So the rice has its 3 with it, even if somebody changes something in main afterwards. This is the same rule as with <code>defer</code>, and it protects you.</p>
<p>It is different if you write a small function on the spot, <code>go func() {{ ... }}()</code>, and use a variable from outside in it. Then there is no copy. The goroutine looks at the variable when it gets that far, and by then it may contain something else. If in doubt, hand it over as a parameter. Then it is clear to everybody what has been packed.</p>
<p>And a goroutine gives nothing back. <code>x := go cook(...)</code> does not exist. It would be like putting on a pot and demanding the finished rice at the same moment. If you need a result, there has to be an agreed place where it is put. In the next section this is a box in a slice, and in the next chapter a channel.</p>
''', kw=['goroutine', 'go statement', 'concurrency', 'lightweight thread', 'main exits'])

K.lesson('wait', 'Waiting with sync.WaitGroup', f'''
<h3>Counting heads before the bus leaves</h3>
<p>A teacher goes to the zoo with 28 children. At four o&rsquo;clock the bus leaves. She could say, &ldquo;We leave in twenty minutes, they will all be here by then.&rdquo; This is the sleep from the last program. Sometimes it is enough, sometimes a child is still standing with the penguins, and mostly one waits for longer than necessary.</p>
<p>She counts instead. 28 have gone off. Each one that comes back crosses itself off. When the counter stands at zero, the bus leaves. Not a second earlier and not a second later.</p>
<p>In Go this counter is called <code>WaitGroup</code>. <code>Add(1)</code> before somebody goes off, <code>Done()</code> when they are back, <code>Wait()</code> at the bus.</p>
{gorun('waitgroup', """
package main

import (
	"fmt"
	"sync"
)

func fetch(id int, sizes []int, wg *sync.WaitGroup) {
	defer wg.Done()
	sizes[id] = (id + 1) * 100
}

func main() {
	var wg sync.WaitGroup
	sizes := make([]int, 4)
	for i := range 4 {
		wg.Add(1)
		go fetch(i, sizes, &wg)
	}
	wg.Wait()
	fmt.Println(sizes)
}
""", {8: 'Pass the WaitGroup as a pointer. A copy would have its own counter.',
      9: 'Done when the function returns, even on an early return.',
      10: 'Each goroutine writes only its own slot, so there is no conflict.',
      17: 'Add before go, never inside the goroutine.',
      20: 'Wait blocks until all four called Done.'})}
<h3>Four who fetch something</h3>
<p>Four are sent off, and each one writes its result into its own box. Number 0 writes 100, number 1 writes 200, and so on. After Wait it says <code>[100 200 300 400]</code>. In which order they came back, one cannot see from it, and it does not matter. Each one had its own box. Nobody could write over anybody else.</p>
<p>Three small things decide whether this works. The Add stands before the <code>go</code>. If the child were only counted once it is at the penguins, then the teacher might look at the counter before that, see a zero, and leave. The Done stands behind a <code>defer</code>, so that it happens even if somebody turns round halfway. And the WaitGroup is handed over with <code>&amp;</code>. If you gave a copy, then the child would cross itself off on a different list, and the bus would stand there until the end of days.</p>
{gorun('wggo', """
package main

import (
	"fmt"
	"sync"
)

func main() {
	var wg sync.WaitGroup
	results := make([]string, 3)
	for i, city := range []string{"Pune", "Delhi", "Chennai"} {
		wg.Go(func() {
			results[i] = "weather for " + city
		})
	}
	wg.Wait()
	fmt.Println(results)
}
""", {12: 'Go 1.25: wg.Go(f) runs f in a goroutine and counts it. No Add or Done to forget.',
      13: 'Since Go 1.22 each loop pass has its own i and city, so this is safe.'})}
<h3>The short form</h3>
<p>Since Go 1.25 there is <code>wg.Go(func() {{ ... }})</code>. It counts, starts and crosses off, all in one. The three mistakes from above are no longer possible. Take this one, whenever you do not need an old version. In the program three towns fetch their weather, and each one again writes into its own box.</p>
<p>If you read older code, you will sometimes see a strange line in the loop, <code>city := city</code>. Before Go 1.22 all of the rounds shared a single variable, and at the end three goroutines all fetched the weather for Chennai. This has been repaired. But the line still stands around in many programs, and now you know what it was for.</p>
<h3>Doing it by hand with a counter</h3>
<p>Take the first program and follow the number. At the beginning 0. In the loop it goes up to 1, 2, 3, 4, unless one of them is already finished in between, then perhaps 1, 2, 1, 2, 3. main comes to <code>Wait</code> and sees, for example, 3. It lies down to sleep. Each Done takes one off. 2, 1, 0. At 0 main is woken up.</p>
<p>If a Done is called too often, the counter would go below zero, and Go stops the program with &ldquo;negative WaitGroup counter&rdquo;. If one is missing, main sleeps for ever, and you get the message about the deadlock. Both are easy to find. The nasty one is the third mistake, the Add in the wrong place, because it mostly goes well. This is one more reason for taking <code>wg.Go</code>.</p>
<p>What a WaitGroup cannot do is pass on an error. If one of the four fails, then the teacher only knows that everybody is back, and not that one of them has a grazed knee. In the chapter on patterns there is <code>errgroup</code>, which can do this as well.</p>
''', kw=['sync.WaitGroup', 'Add', 'Done', 'Wait', 'WaitGroup.Go', 'Go 1.25'])

K.lesson('sched', 'How Go runs goroutines', f'''
<h3>Four cashiers and three hundred customers</h3>
<p>Your computer has perhaps 8 cores. This is how many things it can really do at the same time. And yet a Go program can have 100,000 goroutines. How does this fit together?</p>
<p>In a post office there are four counters and three hundred customers. Each counter serves one. Whoever has to fill in a form in between steps aside, and the next one gets their turn. If one queue is empty and another one long, then some go over. Nobody would think of building three hundred counters, and nobody has to wait until everybody before them has gone home.</p>
{viz('gosched')}
<h3>Watching the queues</h3>
<p>In the animation there are 8 goroutines and two counters, P0 and P1. In the beginning all are standing at P0, because that is where they were started. P1 has nothing to do. So it takes three of them away from P0. This is called work stealing, and in this case it is a virtue.</p>
<p>Each may stay for two units. Whoever is not finished goes to the back again. G1 needs several turns. After 10 units all are done. The work was 18 units altogether. One counter would have needed 18. Two could have managed it in 9 at best, and they needed 10. Nearly perfect.</p>
<p>Now set GOMAXPROCS to 1. Everything still gets done, one after the other, in 18 units. Then set it to 4. It does not take a quarter of the time, since at the end some are standing there with nothing to do while the last one is still being served.</p>
{table(['Part', 'What it is', 'How many'], [
    ['G', 'A goroutine: its stack and where it is in the code', 'as many as you start'],
    ['M', 'An operating system thread that runs Go code', 'grows when goroutines block in system calls'],
    ['P', 'A processor slot with a local run queue (up to 256 goroutines)', 'GOMAXPROCS, default = CPU cores'],
    ['Global run queue', 'Overflow queue shared by all Ps', 'one']])}
<h3>Three letters</h3>
<p>G, M and P. G is a customer, so a goroutine. P is a counter with a queue in front of it. M is the clerk who really works there, a thread of the operating system. When a clerk has to go to the archive for a longer time, because a file has to be read, then a colleague sits down at the counter so that it does not stand empty. This is why there can be more M than P.</p>
<p>You will hardly ever have to do anything with it. But if somebody talks about &ldquo;GOMAXPROCS&rdquo; or shows you a picture with these letters, you know what is meant.</p>
{gorun('runtime', """
package main

import (
	"fmt"
	"runtime"
	"sync"
)

func main() {
	fmt.Println("cores:", runtime.NumCPU() > 0)
	var wg sync.WaitGroup
	for range 100 {
		wg.Add(1)
		go func(wg *sync.WaitGroup) {
			defer wg.Done()
		}(&wg)
	}
	fmt.Println("goroutines started, more than 1 running:", runtime.NumGoroutine() >= 1)
	wg.Wait()
	runtime.GC()
	fmt.Println("after Wait:", runtime.NumGoroutine())
}
""", {10: 'NumCPU is the number of logical cores. The exact number depends on your computer.',
      12: 'Start 100 goroutines. Even 100000 would be fine.',
      18: 'NumGoroutine counts the live goroutines, including main.',
      21: 'Only main is left.'})}
<h3>A hundred, and then one</h3>
<p>The program starts 100 goroutines and waits. At the end <code>NumGoroutine</code> says 1. This is main. All the others are gone and have been cleared away. Remember this function. If in a server this number goes up day after day, then somewhere there are customers standing around who will never be called.</p>
{deep('preemption and containers', '<p>Since Go 1.14 the runtime can interrupt a goroutine that runs a tight loop for more than about 10 ms, so one busy goroutine cannot freeze a P. Since Go 1.25, on Linux, GOMAXPROCS also respects the CPU limit of the container (cgroup), so a pod limited to 2 CPUs gets 2 Ps even on a 64 core machine.</p>')}
<h3>When does a goroutine step aside</h3>
<p>Whenever it has to wait for something. It wants to read from the network, it waits for a lock, it wants to take something from an empty channel. In all these cases it says to the counter by itself, &ldquo;Next, please,&rdquo; and it costs almost nothing, about 100 to 200 billionths of a second. A change between two threads of the operating system takes ten times as long.</p>
<p>If it never waits, because it calculates and calculates, then Go taps it on the shoulder after about 10 milliseconds. So nobody can block a counter for the whole day. In very old versions this was possible, and in the internet you still find advice on it that is no longer needed.</p>
<p>With waiting for the network there is a further refinement. A clerk who has a thousand customers waiting for post does not have to run to a thousand letter boxes. There is one place in the runtime, the netpoller, which asks the operating system, &ldquo;For whom has something arrived?&rdquo; and calls only those. Because of this a Go server can hold 100,000 open connections on which hardly anything happens.</p>
''', kw=['scheduler', 'GMP', 'GOMAXPROCS', 'work stealing', 'run queue', 'preemption', 'NumGoroutine', 'containers'])

K.lesson('versus', 'Concurrency is not parallelism', f'''
<h3>One juggler and three jugglers</h3>
<p>A juggler has three balls in the air. At each moment they touch only one. But they deal with three. Next to them stand three people, and each one throws one ball up and catches it. There three things really happen at the same moment.</p>
<p>The first is concurrency: to have several things on the go at the same time. The second is parallelism: to do several things at the same instant. With one hand one can do the first, for the second one needs several.</p>
<h3>Why this is not hair splitting</h3>
<p>Sunday lunch was concurrency. One person, three pots. It brought a lot, because there was a lot of waiting. If you now peel 100 potatoes, there is nothing to wait for. A second cook would help, but not better planning.</p>
<p>It is the same in a program. If it mostly waits, for the network or a disk, then 1,000 goroutines help even on a single core. If it mostly calculates, compressing films for instance, then more goroutines than cores bring nothing at all. They only push each other away from the stove.</p>
<p>So before you write <code>go</code> anywhere, ask: is this waiting or calculating?</p>
{versus('Goroutines against operating system threads', ['Feature', 'Goroutine', 'OS thread'], [
    ['Starting stack', 'About 2 KB, grows as needed', 'Often 1 to 8 MB, fixed'],
    ['Created by', 'The Go runtime, very fast', 'The operating system, slower'],
    ['Switching', 'In user space, nanoseconds', 'Kernel context switch, microseconds'],
    ['Practical count', 'Hundreds of thousands', 'Thousands'],
    ['Identity', 'No ID you can read, on purpose', 'Thread ID']], 'Goroutines are cheap enough to use one per task, which keeps code simple.')}
<h3>Why not simply threads</h3>
<p>The operating system has threads too, and most languages use them. A thread often reserves 1 megabyte or more for itself, just in case. With 100,000 of them this would be 100 gigabytes. A goroutine begins with 2 kilobytes and only takes more when it needs more. 100,000 of them, 200 megabytes. This fits into a telephone.</p>
<p>Because of this in Go one can write a program as if each customer had their own employee. One goroutine per request, and in it one simply waits when something takes a while. In languages without this one needs complicated constructions with callbacks, so that no expensive thread stands around.</p>
{note('Goroutines that wait forever never get cleaned up. This is a goroutine leak. Every goroutine you start should have a clear way to finish.', 'warn')}
<h3>Telling the two apart by an example</h3>
<p>You want to load 200 pictures from the internet and then reduce each one. Loading takes 300 milliseconds and is nearly all waiting. Reducing takes 50 milliseconds and is pure calculation. You have 8 cores.</p>
<p>With loading, 50 at the same time is perfectly fine. 200 pictures are then there in 4 rounds, so 1.2 seconds, instead of 60 seconds one after the other. With reducing, 8 at the same time is the limit. 200 times 50 milliseconds are 10 seconds of work, divided by 8 is 1.25 seconds. If you start 200 for this, it still takes 1.25 seconds. Only the memory is now full of 200 half finished pictures.</p>
<p>So one program has two different numbers in it, and for each there is a good reason. This is the thinking that you need. Not &ldquo;goroutines are fast&rdquo; but &ldquo;what does this one do while it is taking its time?&rdquo;</p>
''', kw=['concurrency', 'parallelism', 'Rob Pike', 'goroutine versus thread', 'goroutine leak'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Start goroutines with go and wait for them with a WaitGroup.</p>',
        '<p>Pass data as parameters, avoid sharing writes, use wg.Go, know that main does not wait.</p>',
        '<p>The G, M, P scheduler, GOMAXPROCS, preemption, leaks, and when more goroutines stop helping.</p>',
        '<p>Reading scheduler traces (GODEBUG=schedtrace, go tool trace), blocking system calls and handoff, and tuning for containers.</p>')}
{grow('Start goroutines.', 'Coordinate them.', 'Understand the scheduler.')}
<h3>Calculating what it brings</h3>
<p>A page of a web shop needs four things: the product, 40 milliseconds. The reviews, 120. The stock, 30. Recommendations, 90. One after the other it is 280. With four goroutines it is as long as the longest, so 120. You have cut more than half and have not improved a single one of the four.</p>
<p>If you want to get below 120, more goroutines do not help. Then you have to look at the reviews. This is a rule that applies to everything that runs side by side: the slowest decides. And if one of the four needs the result of another, the stock needs the product number for instance, then these two have to go one after the other, 40 plus 30, and only the rest beside them.</p>
<h3>A second example: the removal of the Abubakars</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The Abubakar family is moving from Kano to Kaduna. Father Musa has made a plan. First pack the kitchen, then the bedroom, then the children&rsquo;s room, then dismantle the wardrobe, then wait for the van. According to the plan it takes until nine in the evening.</p>
<p>His mother-in-law looks at the sheet. &ldquo;Why is Zainab only packing the children&rsquo;s room when the kitchen is finished?&rdquo; &ldquo;Because that is number three.&rdquo; &ldquo;Does she need the kitchen for it?&rdquo; He crosses out half of the plan. At eight in the morning everybody begins at the same time, each in their own room.</p>
<p>At ten Musa calls, &ldquo;Are we leaving?&rdquo; and gets into the van. He drives off. His son Ibrahim is still in the bathroom unscrewing the mirror. After four streets the telephone rings. Since then there has been a rule in the family. By the door there is a sheet with a stroke for each one who is still working. Whoever is finished wipes theirs away. Only when nothing is left on it does the engine start.</p>
<p>And there was the business with the stroke. Ibrahim had said, &ldquo;I will make mine when I am upstairs.&rdquo; When Musa looked, there was no stroke. Naturally he thought that everybody was finished. So now Musa makes the strokes himself before he sends somebody off.</p>
<p>A neighbour offers help. Then another. By noon there are fourteen people in the flat. There are two doors and one lift. In the hall they stand with boxes in their arms and let each other pass. &ldquo;It was faster with six,&rdquo; says the mother-in-law.</p>
<p>She watches Zainab. She has tape, paper and a marker, and she is packing three boxes at once. While she looks for something for the first one, she puts something into the second. &ldquo;How do you do that?&rdquo; &ldquo;I only have two hands,&rdquo; says Zainab. &ldquo;But I have three open boxes. I never stand around.&rdquo;</p>
<p>The wardrobe takes three hours. No matter how many people help, only two can stand at it. At one o&rsquo;clock everything is in the van except for the wardrobe. All of them sit on the stairs, eat rice, and wait for two men with a screwdriver. &ldquo;We should have begun with that at six,&rdquo; says Musa.</p>
<h3>A wrong belief</h3>
<p>&ldquo;More goroutines make it faster.&rdquo; The fourteenth helper stands in the hall. Goroutines help with waiting, and they help up to the number of cores with calculating. Beyond this each additional one only costs. And if all of them want to go to the same place, one table in the database or one website, then you have only moved the queue. If you would like to know, measure it with one, with four, with sixteen. The curve becomes flat, and often sooner than one thinks.</p>
{task('squares', 'e', 'Squares in parallel', '<p>Use goroutines and a WaitGroup to fill <code>out[i] = i * i</code> for i from 0 to 4, then print <code>[0 1 4 9 16]</code>.</p>', """
package main

import (
	"fmt"
	"sync"
)

func main() {
	var wg sync.WaitGroup
	out := make([]int, 5)
	_ = &wg
	fmt.Println(out)
}
""", """
package main

import (
	"fmt"
	"sync"
)

func square(i int, out []int, wg *sync.WaitGroup) {
	defer wg.Done()
	out[i] = i * i
}

func main() {
	var wg sync.WaitGroup
	out := make([]int, 5)
	for i := range 5 {
		wg.Add(1)
		go square(i, out, &wg)
	}
	wg.Wait()
	fmt.Println(out)
}
""", '[0 1 4 9 16]\n', 'Add before go, Done in the goroutine, Wait before printing.')}
''', kw=['beginner', 'expert', 'parallel squares'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down what you do on a normal morning, with minutes. Shower, coffee, bread, packing your bag, brushing your teeth. What can run by itself while you do something else? What can only be done one after the other? How long does it take in a row, and how long if you plan it cleverly?</p>
<p>And then say what happens if main is finished and three goroutines are still running. If you see a light going out in your mind, that is right.</p>
{recap([
    '<b>go f()</b> runs f in a new goroutine. Goroutines are tiny (about 2 KB to start).',
    '<b>main does not wait</b>. Use sync.WaitGroup: Add, Done, Wait, or wg.Go since Go 1.25.',
    '<b>Scheduler</b>: Gs run on Ms through GOMAXPROCS Ps, with local queues, work stealing and preemption.',
    '<b>Concurrency</b> is structure, parallelism is running at the same time. Go gives you both.',
    '<b>Every goroutine needs an exit</b>, or it leaks.'],
    'Concurrency 1.2: channels.')}
''', kw=['summary'])

K.quiz('e', 'How do you start a goroutine?', ['thread f()', 'go f()', 'async f()', 'spawn f()'], 1, 'Two letters.', 'The go statement.')
K.quiz('e', 'What happens to running goroutines when main returns?', ['main waits', 'The program ends and they stop', 'They keep running', 'They restart'], 1, 'No waiting.', 'Use a WaitGroup.')
K.quiz('e', 'About how big is a new goroutine stack?', ['2 KB', '1 MB', '8 MB', '64 bytes'], 0, 'Tiny.', 'It starts small and grows.')
K.quiz('e', 'Which call blocks until a WaitGroup reaches zero?', ['Done', 'Wait', 'Add', 'Go'], 1, 'Wait.', 'Wait blocks.')
K.quiz('m', 'Where should wg.Add(1) go?', ['Inside the goroutine', 'Before the go statement', 'After Wait', 'Anywhere'], 1, 'Before go.', 'Otherwise Wait might run before Add.')
K.quiz('m', 'What does wg.Go(f) do (Go 1.25)?', ['Runs f now', 'Adds 1, runs f in a goroutine, calls Done when f returns', 'Waits', 'Panics'], 1, 'Shortcut.', 'It replaces Add, go and Done.')
K.quiz('m', 'What is GOMAXPROCS by default?', ['1', 'The number of CPU cores (or the container CPU limit)', '256', 'Unlimited'], 1, 'One P per core.', 'Go 1.25 also respects container limits.')
K.quiz('m', 'What does a P do when its queue is empty?', ['Sleeps forever', 'Steals goroutines from another P', 'Exits', 'Spins one goroutine'], 1, 'Work stealing.', 'It takes half of a busy queue.')
K.quiz('h', 'Why pass a *sync.WaitGroup and not a WaitGroup?', ['Style', 'A copy has its own counter, so Done would not reach the original', 'Speed', 'Required by vet only'], 1, 'Copies.', 'go vet warns about copying locks.')
K.quiz('h', 'Since which Go version can the runtime preempt a goroutine in a tight loop?', ['Go 1.0', 'Go 1.14', 'Go 1.21', 'Go 1.5'], 1, 'Async preemption.', 'Go 1.14 added signal based preemption.')
K.quiz('x', 'Interview: concurrency against parallelism?', ['Same', 'Concurrency is structuring independent tasks, parallelism is running them at the same instant', 'Parallelism is slower', 'Concurrency needs many cores'], 1, 'Rob Pike.', 'Concurrency is about dealing with lots of things, parallelism about doing lots of things.')

K.calc('e', 'Three dishes take 30, 20 and 10 ms. Cooked at the same time, about how long in total?', '30', 'The longest one.', ['They overlap.', 'The slowest is 30 ms.', eq('about 30 ms')], check=30)
K.calc('e', 'Same dishes one after another?', '60', 'Add them.', ['30 + 20 + 10.', 'No overlap.', eq('60 ms')], check=60)
K.calc('m', '100000 goroutines at 2 KB each. About how many MB of stack?', '200', 'Multiply.', ['100000 &times; 2 KB = 200000 KB.', '/ 1000.', eq('about 200 MB')], check=200, tol=5)
K.calc('m', 'Work of 12 units split evenly over 4 Ps. Time if perfectly parallel?', '3', 'Divide.', ['12 / 4.', 'No overhead.', eq('3 units')], check=3)
K.calc('h', 'A P with 8 goroutines is robbed by an idle P. How many move?', '4', 'Half.', ['Stealing takes half.', '8 / 2.', eq('4')], check=4)
K.calc('h', 'A tight loop holds a P. After about how many ms can Go preempt it?', '10', 'Async preemption.', ['sysmon checks running goroutines.', 'Time slice about 10 ms.', eq('about 10 ms')], check=10)

K.must('go', 'go f(x) starts a goroutine. Arguments are evaluated now. main does not wait.')
K.must('WaitGroup', 'Add before go, defer Done inside, Wait to block. wg.Go(f) since Go 1.25. Pass by pointer.')
K.must('Scheduler', 'G, M, P. GOMAXPROCS Ps (cores or container limit). Local queues, work stealing, preemption after about 10 ms.')
K.must('Cost', 'About 2 KB stack to start, grows on demand. Hundreds of thousands are fine.')
K.must('Hygiene', 'Every goroutine needs a way to end. Pass values as parameters. Write to separate slots or synchronise.')

T = K.topic(
    slug='go-goroutines', topic='go-goroutines', step=(1, 'Goroutines and channels', 'go-c1', 'Goroutines, channels and select.', 'Intermediate'),
    title='Goroutines', short='Goroutines', badge='1.1', minutes=45,
    lead='Run many things at once with goroutines, wait for them with WaitGroup and wg.Go, and see how the G, M, P scheduler shares a few cores among thousands of goroutines.',
    desc='Go goroutines, go statement, sync.WaitGroup, WaitGroup.Go Go 1.25, scheduler, GMP, GOMAXPROCS, work stealing, preemption, NumGoroutine, concurrency versus parallelism, goroutine versus thread, goroutine leak',
    summary='Goroutines, WaitGroup, wg.Go, the scheduler and concurrency against parallelism.',
    keywords=['goroutine', 'WaitGroup', 'scheduler', 'GOMAXPROCS', 'concurrency'],
    recap='<p>A goroutine is a cheap concurrent function. Start it with go, wait with a WaitGroup, and let the scheduler spread the work over the cores.</p>',
    added='2026-12-03')
