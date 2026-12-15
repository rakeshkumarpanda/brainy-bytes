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
{talk('A doctor does not operate before an X ray. Speeding up code is the same: guesses are usually wrong, so you measure first. The loop is simple. Write a benchmark for the slow path. Profile it with pprof to find where time and memory go. Change one thing. Run the benchmark again many times and compare with benchstat. Keep the change only if the numbers really improved. In Go, the biggest wins very often come from making fewer allocations, which also means less work for the garbage collector.')}
{steps('The performance loop', ['Write a realistic benchmark with b.Loop and -benchmem.', 'Profile: go test -cpuprofile and -memprofile, then go tool pprof.', 'Change one thing at a time.', 'Run with -count=10 before and after.', 'Compare with benchstat and keep only real wins.', 'Add the benchmark to CI so speed does not slip back.'])}
{viz('goescape')}
''', kw=['performance', 'optimisation', 'benchmark', 'pprof', 'benchstat', 'measure first'])

K.lesson('alloc', 'Cutting allocations', f'''
{talk('Three habits remove most allocations. If you know how many items a slice will hold, give make the capacity up front, so append never has to grow and copy. Give maps a size hint for the same reason. And when you build text, use strings dot Builder with Grow instead of plus equals. The benchmark below measures each pair on a real machine. Look at the allocs per op column: that number is often more important than the nanoseconds.')}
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
{note('PreSlice shows 0 allocs/op here. The compiler inlined it into the benchmark and saw that the slice never leaves, so it placed the array on the stack. Preallocation plus escape analysis removed every heap allocation.', 'tip')}
''', kw=['allocations', 'make capacity', 'map size hint', 'strings.Builder', 'allocs/op', 'benchmem'])

K.lesson('reuse', 'Reusing memory and other tricks', f'''
{talk('When a program creates the same kind of temporary buffer thousands of times a second, sync dot Pool can recycle them, like a restaurant washing and reusing plates instead of buying new ones. Remember that the pool may drop items at any GC, so it is only a cache. Other common wins are passing big structs by pointer in hot loops, avoiding conversions between string and byte slices, keeping hot data close together in slices instead of maps of pointers, and turning on profile guided optimisation.')}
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
{table(['Trick', 'Why it helps'], [
    ['Profile guided optimisation', 'Put a CPU profile as default.pgo in the main package. The Go team reports typical gains of 2 to 14 percent.'],
    ['Slices of structs', 'Data sits together in memory, so the CPU cache works well'],
    ['Avoid needless interfaces in hot loops', 'Boxing a value in an interface can allocate'],
    ['Buffered I/O', 'bufio cuts system calls'],
    ['Right sized concurrency', 'More goroutines than work causes contention, measure it']])}
{note('Readable code first. Optimise only the paths a profile shows are hot, and keep the benchmark next to the change so the next person knows why the code looks the way it does.', 'warn')}
''', kw=['sync.Pool', 'PGO', 'default.pgo', 'cache friendly', 'hot path'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Write a benchmark and read ns/op.</p>',
        '<p>Use -benchmem, preallocate slices and maps, use strings.Builder.</p>',
        '<p>CPU and heap profiles, benchstat, sync.Pool, PGO, escape analysis.</p>',
        '<p>Execution traces, lock contention profiles, CPU cache effects, SIMD experiments, tuning whole fleets.</p>')}
{grow('Measure.', 'Remove allocations.', 'Tune systems.')}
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
