# Under the hood 1.2: performance. Checked against the Go docs on diagnostics (pprof, trace), the testing package
# (benchmarks, b.Loop in Go 1.24, -benchmem, ReportAllocs), golang.org/x/perf/cmd/benchstat, sync.Pool, the PGO guide
# (default.pgo in the main package, on by default since Go 1.21, typical 2 to 14 percent gains reported by the Go
# team), strings.Builder.Grow, make with capacity, and maps with a size hint. Benchmark numbers are one real run on
# the build machine with Go 1.27.4 and will differ on other computers.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-perf')
K = Kit()

K.lesson('method', 'Measure first, then optimise', f'''
<h3>The way to work</h3>
<p>Somebody is late for work every day. &ldquo;I have to drive faster,&rdquo; they say, and buy a sports car. It goes 220. The way to work is 8 kilometres. 11 minutes of driving, then 14 minutes of looking for a parking space. The sports car saves one minute. A place that they rent would save 14.</p>
<p>People who make programs faster do this all the time. They look at the code, see something that looks slow, and rebuild it for two days. Then it is 1 percent faster, since only 2 percent of the time was spent there. The other 98 were spent somewhere nobody had looked.</p>
{steps('The performance loop', ['Write a realistic benchmark with b.Loop and -benchmem.', 'Profile: go test -cpuprofile and -memprofile, then go tool pprof.', 'Change one thing at a time.', 'Run with -count=10 before and after.', 'Compare with benchstat and keep only real wins.', 'Add the benchmark to CI so speed does not slip back.'])}
<h3>Going through the six steps</h3>
<p>Write a benchmark that is similar to real life. If you test with 10 elements, although in reality there are 100,000, then you are optimising a different program.</p>
<p>Then make a profile. <code>go tool pprof</code> shows where the time goes. In the profile there is nearly always something you did not expect. JSON. Copying. Printing. Waiting for a lock.</p>
<p>Then change one thing. Not three. If you change three and it becomes 20 percent faster, then possibly one has brought 35 and another cost 15.</p>
<p>Measure ten times before and ten times after, and let <code>benchstat</code> compare. Computers fluctuate, by 5 percent and more, because of the temperature and because of whatever else is running. benchstat tells you whether the difference is more than chance. If there is a <code>~</code> there, then it is nothing. Then take it back, even if you like it.</p>
{viz('goescape')}
<h3>Why Go looks at the heap first</h3>
<p>In this animation there is the question from the last chapter: desk or archive. With &ldquo;returning &x&rdquo; it moves to the heap. Choose the version with the copy, and it stays on the stack. Then the one with fmt, and it escapes although one would not expect it.</p>
<p>Why does this come right at the beginning of a chapter about speed? Because in Go programs the same thing is found again and again. Not the calculating is slow, but the ordering of memory. One order costs 25 to 100 billionths of a second, and in addition later somebody has to clean it up. In this time a processor can carry out several hundred additions.</p>
<h3>How to read a flame graph</h3>
<p>pprof can draw a picture in which there are many bars lying on top of each other. It looks difficult and is not. Each bar is a function. How wide it is says how much of the time was spent in it. What lies on top of it is what it called. The colour means nothing.</p>
<p>Look for wide ones, never for high ones. A high, narrow tower is only a long chain of calls that goes quickly. If you find a wide bar with <code>json.Marshal</code> and one on top with <code>reflect</code>, then you know: a third of the time goes into making JSON. Then go down until you reach a function of your own. There you ask, &ldquo;Do we have to do this at all, and why so often?&rdquo; Often it turns out that the same object is turned into JSON for each of 200 listeners, and once would be enough.</p>
<p>You get such a picture with <code>go tool pprof -http=:8081 cpu.out</code>. Do it once with a program of yours that is not slow at all. Then you know what healthy looks like.</p>
''', kw=['performance', 'optimisation', 'benchmark', 'pprof', 'benchstat', 'measure first'])

K.lesson('alloc', 'Cutting allocations', f'''
<h3>Going to the shop 1,000 times</h3>
<p>You need 1,000 eggs. You go with a box for one egg, come back, notice that it is not enough, buy one for two, move the egg over, one for four, and so on. Or you say at the beginning, &ldquo;I need 1,000&rdquo;, and fetch one large box.</p>
<p><code>append</code> on an empty slice is the first way. It buys a new box each time when the old one is full, and moves everything over. <code>make([]int, 0, 1000)</code> is the second.</p>
{gomodule('alloc', {'go.mod': 'module example.com/perf\n\ngo 1.27\n', 'perf.go': """
package perf

import "strings"

func GrowSlice(n int) []int {
	var s []int
	for i := range n {
		s = append(s, i)
	}
	return s
}

func PreSlice(n int) []int {
	s := make([]int, 0, n)
	for i := range n {
		s = append(s, i)
	}
	return s
}

func GrowMap(n int) map[int]int {
	m := map[int]int{}
	for i := range n {
		m[i] = i
	}
	return m
}

func PreMap(n int) map[int]int {
	m := make(map[int]int, n)
	for i := range n {
		m[i] = i
	}
	return m
}

func JoinPlus(words []string) string {
	s := ""
	for _, w := range words {
		s += w + ","
	}
	return s
}

func JoinBuilder(words []string) string {
	var b strings.Builder
	b.Grow(len(words) * 8)
	for _, w := range words {
		b.WriteString(w)
		b.WriteByte(',')
	}
	return b.String()
}
""", 'perf_test.go': """
package perf

import "testing"

var words = func() []string {
	w := make([]string, 100)
	for i := range w {
		w[i] = "gopher"
	}
	return w
}()

func BenchmarkGrowSlice(b *testing.B) {
	for b.Loop() {
		GrowSlice(1000)
	}
}

func BenchmarkPreSlice(b *testing.B) {
	for b.Loop() {
		PreSlice(1000)
	}
}

func BenchmarkGrowMap(b *testing.B) {
	for b.Loop() {
		GrowMap(1000)
	}
}

func BenchmarkPreMap(b *testing.B) {
	for b.Loop() {
		PreMap(1000)
	}
}

func BenchmarkJoinPlus(b *testing.B) {
	for b.Loop() {
		JoinPlus(words)
	}
}

func BenchmarkJoinBuilder(b *testing.B) {
	for b.Loop() {
		JoinBuilder(words)
	}
}
"""}, cmd=(('go', 'test', '-run', 'x', '-bench', '.', '-benchmem', '-benchtime', '2000x', '.'),), notes={
    'perf.go': {6: 'Starts with no room, so append grows and copies several times.',
                14: 'One allocation with room for all n items.',
                22: 'The map grows and rehashes as it fills.',
                30: 'A size hint lets the map allocate once.',
                40: 'Each += builds a brand new string.',
                47: 'Grow reserves space once.'}},
    title='Before and after, measured with -benchmem (one real run)')}
<h3>Reading the three pairs</h3>
<p>The column on the right, allocs/op, is how many boxes were bought in each run.</p>
<p>Slice: 12 boxes, 25,208 bytes, 9,548 billionths of a second. With the size from the start: 0 boxes and 487. This is nearly 20 times faster. The zero is a little too good to be true. The compiler saw that the result is thrown away here, and put the slice on the desk. In a real program, in which you use the slice afterwards, it would be 1. This too is a lesson. Whoever reads a benchmark must always ask what has been left out.</p>
<p>Map: from 20 to 5, from 65,012 to 21,572. Three times. A map has to sort everything into new places when it grows, and saying the size beforehand saves this.</p>
<p>Text: 100 boxes against 1. 17,837 against 564, more than 30 times. With <code>+=</code> in a loop, each time a new text is created and the old one is copied into it. With 100 words this is 1 plus 2 plus 3 and so on up to 100, together about 5,000 words that are copied in order to have 100. With 1,000 words it would be half a million. A page that works well in testing and suddenly takes seconds with a large customer often has precisely this line in it.</p>
{note('PreSlice shows 0 allocs/op here. The compiler inlined it into the benchmark and saw that the slice never leaves, so it placed the array on the stack. Preallocation plus escape analysis removed every heap allocation.', 'tip')}
<h3>Three habits that cost nothing</h3>
<p>If you know how many there will be, then say so. When building text in a loop, take a <code>strings.Builder</code>. When you turn something into another list, <code>make([]T, 0, len(input))</code>. These are not optimisations over which one has to think for a long time. They are as easy to read as the other version. Do them always.</p>
<p>Everything beyond that you only do if the profile says so.</p>
<h3>Where the 12 comes from</h3>
<p>The 12 orders in the slice benchmark can be followed. An empty slice gets room for 1, then for 2, 4, 8, 16, 32, 64, 128, 256, 512. Up to here it always doubles. These are 10. From 256 on it slowly becomes less than double, so 848, and then 1,280. This makes 12, and now 1,000 fit.</p>
<p>All the boxes together are 25,208 bytes. The one that is needed in the end is 8,000. So more than two thirds were for the rubbish, and in addition each number was moved over about twice. If you say 1,000 at the beginning, then none of this happens. This is the whole secret behind the difference of twenty times.</p>
<h3>What about strings and bytes</h3>
<p>There is a place where memory is ordered without its being seen. <code>[]byte(s)</code> and <code>string(b)</code> make a copy each time. In a handler that turns a body into a string, cuts it, turns it back into bytes and passes it on, the same text lies in the memory four times.</p>
<p>Stay with one of the two. Nearly all the functions from the package strings exist in the same form in the package bytes. If something comes in as bytes and goes out as bytes, then it never has to be a string in between. In the comparison and in the search in a map, <code>m[string(b)]</code>, the compiler is by the way clever enough to leave out the copy. So there you do not need any tricks.</p>
''', kw=['allocations', 'make capacity', 'map size hint', 'strings.Builder', 'allocs/op', 'benchmem'])

K.lesson('reuse', 'Reusing memory and other tricks', f'''
<h3>The plates at the wedding</h3>
<p>200 guests, five courses. This is 1,000 plates. Nobody buys 1,000. One has 250, washes up, and uses them again. <code>sync.Pool</code> is the washing up kitchen for buffers.</p>
{gorun('pool', """
package main

import (
	"bytes"
	"fmt"
	"sync"
)

var bufPool = sync.Pool{
	New: func() any {
		fmt.Println("  new buffer made")
		return new(bytes.Buffer)
	},
}

func render(name string) string {
	buf := bufPool.Get().(*bytes.Buffer)
	buf.Reset()
	defer bufPool.Put(buf)
	buf.WriteString("Hello, ")
	buf.WriteString(name)
	return buf.String()
}

func main() {
	for _, n := range []string{"Asha", "Ravi", "Meena"} {
		fmt.Println(render(n))
	}
}
""", {9: 'A pool of reusable buffers.',
      10: 'New runs only when the pool is empty.',
      17: 'Take a buffer, or get a new one.',
      18: 'Always reset what you take from a pool.',
      19: 'Give it back when done.',
      27: 'Usually only the first call makes a new buffer.'}, title='sync.Pool recycles buffers')}
<h3>Three greetings and one buffer</h3>
<p><code>new buffer made</code> appears once. Then come the three greetings. Asha&rsquo;s made the buffer necessary, Ravi and Meena got the same one, washed.</p>
<p><code>buf.Reset()</code> directly after taking it is the washing. If you forget this, then there is &ldquo;Hello, AshaHello, Ravi&rdquo;. And imagine this in a web server: on the page for one customer there is something from the other one. This is the worst thing that can happen with a pool, and it has happened to large companies. Always wash when taking it out, not when putting it back. Then nobody can forget it who is putting something in.</p>
<p><code>return buf.String()</code> makes a copy. This is important. If one returned the bytes of the buffer themselves, then the next one would write into the plate from which somebody is still eating.</p>
<p>And the pool is allowed to throw things away at any time. When cleaning up, the garbage collector empties it. So never put something in it that has to stay, such as a connection to the database.</p>
{table(['Trick', 'Why it helps'], [
    ['Profile guided optimisation', 'Put a CPU profile as default.pgo in the main package. The Go team reports typical gains of 2 to 14 percent.'],
    ['Slices of structs', 'Data sits together in memory, so the CPU cache works well'],
    ['Avoid needless interfaces in hot loops', 'Boxing a value in an interface can allocate'],
    ['Buffered I/O', 'bufio cuts system calls'],
    ['Right sized concurrency', 'More goroutines than work causes contention, measure it']])}
<h3>What else brings something</h3>
<p>PGO sounds complicated and is the cheapest one on the list. You take a CPU profile from real operation, call it <code>default.pgo</code>, put it beside your main, and build. The compiler now knows which functions are called a million times, and takes more trouble there. 2 to 14 percent, without changing a line.</p>
<p>Slices of structs. A slice with 1,000 structs lies in the memory like books on a shelf, one beside another. A slice with 1,000 pointers is a list with addresses, and one runs through the town. The processor fetches memory in pieces of 64 bytes. If the next one is already in it, then it costs one billionth, otherwise up to 100.</p>
{note('Readable code first. Optimise only the paths a profile shows are hot, and keep the benchmark next to the change so the next person knows why the code looks the way it does.', 'warn')}
<h3>When a pool makes it worse</h3>
<p>A pool is worth it if the things are large, are needed very often, and do not live long. A buffer with 64 kilobytes, 5,000 times per second: yes. A small struct with three numbers: no. Fetching it from the pool then costs as much as making a new one, and you have gained an opportunity for the mistake with the unwashed plate.</p>
<p>There is one more trap. Once there comes a request with 50 megabytes. The buffer grows, goes back to the pool, and from then on lies there with its 50 megabytes for requests that need 2 kilobytes. So look when putting back: if it is larger than 64 kilobytes, let it go. The standard library does this in the package fmt, in precisely this way. Look at <code>free</code> in <code>print.go</code>. Five lines, with a comment that explains it.</p>
<h3>Many cooks at one sink</h3>
<p>More goroutines do not always help. If all of them are fighting for the same lock, then they stand in a queue, and the time for changing over comes on top. In the profile you then see much time in <code>sync.(*Mutex).Lock</code>. The way out is mostly not a cleverer lock but less that is shared. Let each worker count for itself, and add up at the end. You know this from the exam marking and from counting sheep in the evening: everybody counts their own meadow, and only the totals are called out.</p>
''', kw=['sync.Pool', 'PGO', 'default.pgo', 'cache friendly', 'hot path'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<h3>Setting a budget beforehand</h3>
<p>Before somebody begins to optimise, there should be a number on the table at which one stops. &ldquo;The search page should be there in 200 thousandths for 95 of 100 people.&rdquo; Then divide it up. Network 50, database 80, own code 30, reserve 40. If one part goes over its share, one sees at once whose turn it is.</p>
<p>Without such a number optimising has no end. From 180 to 170, to 165. It is fun, and it makes the code harder to read with every step. With the number you can say after two days, &ldquo;Done,&rdquo; close the profile, and do something that a customer notices.</p>
{ladder('<p>Write a benchmark and read ns/op.</p>',
        '<p>Use -benchmem, preallocate slices and maps, use strings.Builder.</p>',
        '<p>CPU and heap profiles, benchstat, sync.Pool, PGO, escape analysis.</p>',
        '<p>Execution traces, lock contention profiles, CPU cache effects, SIMD experiments, tuning whole fleets.</p>')}
{grow('Measure.', 'Remove allocations.', 'Tune systems.')}
<h3>How much can come out of it at all</h3>
<p>Before you begin, work out the best case. A request takes 200 milliseconds. 150 of these are the database, 30 the network, 20 your Go code. If you make your code ten times faster, you save 18. From 200 to 182. Two weeks of work, and nobody notices it.</p>
<p>If on the other hand you put an index in the database, from 150 to 5, then from 200 it becomes 55. Half an hour.</p>
<p>There is a law for this, named after Gene Amdahl. What you make faster can at most bring as much as its share in the whole. It sounds obvious. It is written on hardly any whiteboard, though, and it is forgotten every week.</p>
<p>If your service has a processor load of 80 percent on 40 machines, then it is different. If you save 25 percent, ten machines are no longer needed. So the question &ldquo;Is it worth it?&rdquo; has two different answers, one for the time that a customer waits, and one for the bill at the end of the month.</p>
<h3>A second example: Marit&rsquo;s waffles in Røros</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At the winter market in Røros Marit Haugen has a stall with waffles. The queue is long, and people go away again. &ldquo;I need a second iron,&rdquo; she says. It costs 6,000 kroner.</p>
<p>Her daughter Ingeborg sits down on a crate with a stopwatch. For an hour she writes down where the time goes, for each waffle. Baking, 90 seconds. But there are four irons, so this makes one every 22 seconds. Then: fetching jam from the cellar, since there is only one glass on the counter each time, 14 seconds per waffle on average. Looking for change, 11. Folding a paper plate, 5. &ldquo;The iron is not what is holding you up,&rdquo; says Ingeborg.</p>
<p>They change one thing per day, since Ingeborg insists on it. On the first day there are ten glasses of jam on the counter. 14 seconds become 1. On the second day there is a bowl with change already sorted. On the third Marit wants to use thinner batter, because it bakes faster. It does. But the waffles tear, and every third one has to be made again. On the fourth day they go back to the old one. If she had begun with everything on the first day, then she would never have found out what it was.</p>
<p>With the batter she used to begin each morning in a small bowl, notice that it was not enough, tip it into a larger one, and then into a larger one still. On Saturdays she had four bowls to wash before the first guest came. Now she asks the evening before how many coaches have announced themselves, and takes the large bucket straight away.</p>
<p>She got real plates in the third year. 60 of them, and a tub with hot water. They go round and round. On one evening it had to be quick, and the boy who was helping put one back without washing it. A woman got a waffle with the fish sauce from the stall next door. Marit has made it a rule that one does not wash when putting away, but when taking. &ldquo;Whoever puts a waffle on it wipes it first. Then it does not matter who was tired before.&rdquo;</p>
<p>At the end of the week it was twice as many per hour. The four irons are still the same ones. Someone from the paper asked Ingeborg for the secret. &ldquo;I sat on a crate,&rdquo; she said.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Go is fast, so my program is fast.&rdquo; Go gives you a fast engine. A loop in which somebody asks the database 5,000 times is slow in any language. And the reverse is also true. A program in a &ldquo;slow&rdquo; language that asks once beats it. Nearly all of the great improvements come from no longer doing something, not from doing the same thing more quickly.</p>
{task('pre', 'e', 'Preallocate', '<p>Change <code>squares</code> to create the slice with the right capacity. It must print <code>[0 1 4 9 16] cap 5</code>.</p>', """
package main

import "fmt"

func squares(n int) []int {
	var s []int
	for i := range n {
		s = append(s, i*i)
	}
	return s
}

func main() {
	s := squares(5)
	fmt.Println(s, "cap", cap(s))
}
""", """
package main

import "fmt"

func squares(n int) []int {
	s := make([]int, 0, n)
	for i := range n {
		s = append(s, i*i)
	}
	return s
}

func main() {
	s := squares(5)
	fmt.Println(s, "cap", cap(s))
}
""", '[0 1 4 9 16] cap 5\n', 'make([]int, 0, n) gives length 0 and capacity n.')}
''', kw=['beginner', 'expert', 'preallocate'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take something from your everyday life that takes too long, getting ready in the morning or cooking. Measure for three days where the time goes, with a clock and a sheet of paper. Before you begin, write down what you expect. Then compare.</p>
<p>And calculate the best case for this one: a page takes 800 milliseconds. 500 of these are 100 single queries, 200 are pictures, 100 the Go code. What do you do first, and what would come out at best?</p>
{recap([
    '<b>Measure first</b>: benchmark, profile, change one thing, compare with benchstat.',
    '<b>Fewer allocations</b>: make with capacity, map size hints, strings.Builder with Grow.',
    '<b>Reuse</b>: sync.Pool for hot temporary buffers. Always Reset.',
    '<b>Compiler help</b>: escape analysis, inlining, PGO with default.pgo.',
    '<b>Readable first</b>: optimise only hot paths a profile shows.'],
    'Under the hood 1.3: reflection and unsafe.')}
''', kw=['summary'])

K.quiz('e', 'What should come before optimising?', ['Rewriting', 'Measuring with benchmarks and profiles', 'Adding goroutines', 'Guessing'], 1, 'Measure.', 'Guesses are often wrong.')
K.quiz('e', 'Which flag shows allocations per op?', ['-race', '-benchmem', '-cover', '-v'], 1, 'benchmem.', 'allocs/op.')
K.quiz('e', 'make([]int, 0, 100) gives?', ['Length 100', 'Length 0, capacity 100', 'Capacity 0', 'A map'], 1, 'Room for 100.', 'append will not grow until 100.')
K.quiz('e', 'Best way to build a long string in a loop?', ['+=', 'strings.Builder', 'fmt.Sprint each time', 'A map'], 1, 'Builder.', 'Grow first if you know the size.')
K.quiz('m', 'What tool compares benchmark runs statistically?', ['pprof', 'benchstat', 'vet', 'gofmt'], 1, 'benchstat.', 'golang.org/x/perf.')
K.quiz('m', 'What must you do with an object from sync.Pool?', ['Nothing', 'Reset it before use', 'Close it', 'Lock it'], 1, 'Reset.', 'It may hold old data.')
K.quiz('m', 'Can sync.Pool drop items?', ['Never', 'Yes, at any GC', 'Only on exit', 'Only if full'], 1, 'It is a cache.', 'Not storage.')
K.quiz('m', 'Where does a PGO profile go?', ['/tmp', 'default.pgo in the main package', 'go.mod', 'GOPATH'], 1, 'default.pgo.', 'Used automatically since Go 1.21.')
K.quiz('h', 'Why can fewer allocations make code faster twice over?', ['They do not', 'Less allocation work now and less GC work later', 'Smaller binary', 'Less I/O'], 1, 'Two costs.', 'GC scales with allocation rate.')
K.quiz('h', 'Why might a slice of structs beat a map of pointers?', ['Shorter code', 'Data is contiguous, so the CPU cache works better', 'Maps are buggy', 'GC skips slices'], 1, 'Locality.', 'Pointer chasing is slow.')
K.quiz('x', 'Interview: a Go service uses 40 percent CPU in GC. What do you do?', ['Buy servers', 'Heap profile, find top allocators, preallocate or reuse, then consider GOGC or GOMEMLIMIT', 'Turn off GC', 'Rewrite in C'], 1, 'Profile allocations.', 'Fix the source, then tune.')

K.calc('e', 'In the run, GrowSlice made 12 allocs/op and PreSlice 0. How many allocations does preallocation save per call?', '12', 'Subtract.', ['12 &minus; 0.', 'Each growth step was one allocation.', eq('12')], check=12)
K.calc('e', 'A string of 100 words of 7 bytes each ("gopher" plus a comma). Bytes?', '700', '100 &times; 7.', ['6 letters + 1 comma.', '&times; 100.', eq('700')], check=700)
K.calc('m', 'Old: 3000 ns/op, new: 1200 ns/op. Speedup factor?', '2.5', 'Old / new.', ['3000 / 1200.', 'About two and a half times.', eq('2.5&times;')], check=2.5)
K.calc('m', 'A handler allocates 40 KB per request at 5,000 requests a second. MB allocated per second?', '200', 'Multiply.', ['40 &times; 5,000 = 200,000 KB.', '/ 1000.', eq('200 MB/s')], check=200)
K.calc('h', 'PGO gives 8 percent less CPU on a fleet of 50 servers. Servers saved?', '4', '8% of 50.', ['0.08 &times; 50.', 'If load scales with CPU.', eq('4 servers')], check=4)
K.calc('h', 'Cutting allocations halves the allocation rate. With the same GOGC, GC cycles per second change by what factor?', '0.5', 'Cycles follow allocation rate.', ['Same heap target.', 'Half the bytes to reach it.', eq('0.5&times; as many cycles')], check=0.5)

K.must('Loop', 'Benchmark with b.Loop and -benchmem, profile with pprof, change one thing, -count=10, benchstat.')
K.must('Slices and maps', 'make([]T, 0, n) and make(map[K]V, n) when the size is known.')
K.must('Strings', 'strings.Builder with Grow, WriteString, WriteByte. Avoid += in loops.')
K.must('Reuse', 'sync.Pool{New: ...}, Get, Reset, defer Put. Pools can drop items at any GC.')
K.must('Compiler', 'go build -gcflags=-m for escapes and inlining. default.pgo for PGO. Readable code first.')

T = K.topic(
    slug='go-perf', topic='go-perf', step=(1, 'Under the hood', 'go-p1', 'The runtime, the GC and performance.', 'Expert'),
    title='Performance: measure, then optimise', short='Performance', badge='1.2', minutes=45,
    lead='Make Go code faster the professional way: benchmark and profile first, cut allocations with capacity hints and strings.Builder, reuse memory with sync.Pool, and let the compiler help with escape analysis and PGO.',
    desc='Go performance optimisation, benchmarks benchmem allocs per op, benchstat, pprof, preallocate slices maps make capacity, strings.Builder Grow, sync.Pool, escape analysis, profile guided optimisation default.pgo',
    summary='Measure, cut allocations, reuse memory and use PGO.',
    keywords=['performance', 'allocations', 'sync.Pool', 'PGO', 'benchstat'],
    recap='<p>Measure, remove allocations on hot paths, reuse buffers, and keep code readable everywhere else.</p>',
    added='2026-12-04')
